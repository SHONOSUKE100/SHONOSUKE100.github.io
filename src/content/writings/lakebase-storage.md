---
title: "What Lies Beyond a Cache Miss: Inside Lakebase's Storage Design"
locale: en
description: "Why doesn't Postgres get slow when it gives up its local disk? I follow storage disaggregation, the WAL, and page reconstruction, and build a toy page store in Python to think it through."
publishedAt: 2026-12-02
category: "engineering-systems"
tags: ["database", "storage", "cache"]
draft: false
---

## Introduction

A while ago I wrote [LRU vs. LFU vs. ARC: Which One Wins on Hit Rate?](/writing/buffer-pool-arc/). In it, I implemented cache replacement policies and compared which pages to keep in limited memory.

After that, I went to [Data + AI World Tour Tokyo 2026](/writing/data-ai-world-tour-tokyo-2026/) and heard about Lakebase, the Postgres offered by Databricks. Lakebase separates compute from storage and uses object storage such as S3 as the foundation for durability.

Studying CMU's database course, I keep running into the question of how to reduce disk access. So a design that deliberately uses storage slower than a local disk caught my attention.

The last article was about what to keep in the cache. This time, I want to look at what happens when the page you want isn't in the cache.

Here is the conclusion up front:

> The place where data is stored durably and the place where data is read quickly don't have to be the same. But separating them means rethinking not only the cache, but also how writes work and how pages are stored.

This article focuses on Lakebase's OLTP storage, the foundation underneath LTAP, rather than LTAP (combining row and columnar formats) itself.

## Where Does a Database Usually Read Data From?

Postgres manages tables and indexes in fixed-size units called pages. The default page size is 8 KB. If the page you need is already in the buffer pool in memory (`shared_buffers` in Postgres), there's no need to go to disk.

A typical Postgres uses the OS page cache in addition to its buffer pool. Simplified, the read path looks like this:

```text
Query Executor
    ↓
Shared Buffers      ← managed by Postgres
    ↓ miss
OS Page Cache       ← managed by the OS
    ↓ miss
Data File (SSD)
```

The model in the previous article assumed 0.1 µs for a read from memory and 100 µs for a read from SSD. With hit rate h, the average time is:

```text
average time = h × T_hit + (1 − h) × T_miss
```

What if a miss went to remote storage at 10 ms instead of an SSD at 100 µs? At the same 99% hit rate, the average goes from about 1.1 µs to about 100.1 µs. These times are assumptions for illustration, not measurements of Postgres or Lakebase.

Having a cache doesn't mean the storage behind it can be anything.

## Why Separate Storage Anyway?

Lakebase is an OLTP database for applications. You use it for things like registering orders, fetching user information, or serving recommendations computed on the analytics platform back to an app. It is not a drop-in replacement for analytics engines that scan large amounts of data.

What changes when storage is separated? Let's take read replicas as an example.

Say you have a 1 TB database. Writes are keeping up fine, but read requests have grown, and you want to add two more servers for reads.

With traditional Postgres physical replication, each replica has its own data files and applies the WAL it receives from the primary. You only wanted more CPU and memory for reads, but you also need another copy of the data files.

![Traditional physical replication versus shared storage](/images/writings/lakebase-storage/en/replicas.png)

*Figure 1: Adding two read replicas to a 1 TB database, conceptually. Replication inside the storage for fault tolerance, history, and similar details are not shown.*

In Lakebase, durable storage is a service independent of compute. You start another compute that fetches the pages it needs from the same storage, which adds read capacity without copying the whole database. Databricks' [post on read replicas](https://www.databricks.com/blog/rethinking-read-replicas-lakebase-architecture) explains this design in detail.

The same idea makes it easier to stop idle compute (scale to zero) or restart failed compute on another machine. Combined with storage that can look up history, it also enables branching: creating a new database from a point in the past.

"Distributed" here doesn't mean splitting one SQL query across several computes. Read replicas mainly spread different queries over separate computes. And the write capacity of the primary doesn't grow with the number of replicas.

Regular Postgres can also use network block storage such as EBS and swap out its compute. What sets Lakebase apart isn't just physical separation, but a storage layer built for databases that understands page versions.

## Just Swapping the Local Disk for S3 Doesn't Work

With data files on a local file system, you can read and write the range that holds a given page. For example, you can overwrite just one 8 KB page at some position in a file.

Ordinary object storage isn't a block device made for partial overwrites like that. You can read part of an object with a range GET, but updates generally mean creating or replacing an object. And every access goes over the network.

| | Files on a local SSD | Object storage |
| --- | --- | --- |
| Access | Local I/O | Over the network |
| Overwriting a small range | Possible | Not possible for ordinary objects |
| Capacity and durability | Depends on the machine and setup | Provided by the storage service |

So instead of putting Postgres data files on S3 as is, you have to change the read/write interface the database sees.

Lakebase's design makes reads and writes asymmetric:

- Writes: send a log of changes.
- Reads: ask for a page as of a point in time.

## Treating Writes as WAL

### Why Do We Need a WAL?

When a page in the buffer pool is modified, the page in memory temporarily differs from the page in storage. Such a page is called a dirty page.

Say you change a record's balance from 1000 to 1500. If the system crashes while the modified page exists only in memory, the change is lost.

Writing every modified page to disk on each commit would help durability, but it causes random I/O across many pages, and you would still need a separate mechanism to update several pages atomically.

Postgres uses WAL (write-ahead logging). It records a log that can restore the changes, and makes the WAL for a page durable before the data page itself. With normal synchronous commit, it can report success once the WAL up to the commit record is durable. The data pages don't need to be written at commit time.

After a crash, replaying the log restores changes that hadn't reached the data files. This is called redo. Because the WAL is append-only, it's easier to batch I/O than writing out modified pages one by one.

The WAL stores binary change records about pages and transactions, not SQL statements. An LSN (log sequence number) marks a position in the WAL stream. Below I use integers for simplicity, but a real LSN is a byte position in the log.

### Safekeepers and the Pageserver

Instead of writing the WAL produced by compute to a local durable disk, Lakebase sends it to a service called the Safekeepers. Once a majority (quorum) of the Safekeepers acknowledge the WAL, the commit is complete.

But storing the WAL alone isn't enough to run queries. The Postgres executor wants 8 KB pages, not a list of log records.

So there's a Pageserver that receives the WAL and rebuilds pages as of the point in time you need.

![How Lakebase's Compute, Safekeepers, Pageserver, and object storage relate](/images/writings/lakebase-storage/en/architecture.png)

*Figure 2: Lakebase's read and write paths. Streaming WAL from the Safekeepers and writing out to long-term storage happen independently of the commit response.*

In this setup, a commit doesn't wait for files to be written to object storage. The cost of network round trips and agreement with the Safekeepers remains, though. Compared with syncing only to a local SSD, you need to account for that extra latency.

For details, I referred to the [official Postgres documentation on WAL](https://www.postgresql.org/docs/current/wal-intro.html) and [Object Storage + WAL](https://www.databricks.com/blog/object-storage-wal-lakebase-postgres-agentic-era).

## How Are Pages Rebuilt?

Now for what I was most curious about: what's inside the Pageserver.

### Image Layers and Delta Layers

The WAL is ordered by when changes happened. Page A changes, then page B, then page A again, and so on.

To read by page, the log must be searchable per page. The Pageserver identifies data by page key and LSN, and stores it mainly as two kinds of files:

| File | What it stores |
| --- | --- |
| Image layer | The full state of the pages in a key range at a specific LSN |
| Delta layer | Change records (WAL records or page images) within a key range and LSN range |

Say page A is 1000 at LSN 100, then changes by +500 at 110, +300 at 130, and +200 at 160. If a new image is created at LSN 140, a request for the state at LSN 170 only needs to apply the one change at 160.

![Rebuilding a page from an image and deltas](/images/writings/lakebase-storage/en/reconstruction.png)

*Figure 3: Applying deltas on top of an image. The additions are only for illustration; in reality, physical page changes are replayed.*

`GetPage(PageKey, LSN)` collects the history it needs going backward from the requested LSN, and once it finds an image to start from, applies the collected changes from oldest to newest.

When changes are small, storing them as deltas saves space compared with storing a full page every time. But with nothing but deltas, every read would have to apply a huge number of changes. Images keep that reconstruction cost down.

### Why an LSM Tree?

When I studied log-structured storage in the CMU course, the design was to write changes to new files instead of randomly rewriting existing ones, and to tidy up later. The Pageserver uses a similar idea.

It accumulates incoming WAL, and when enough has built up, writes it out as a new delta layer (flush). Layer files, once created, are not modified. That fits well with object storage, where partial overwrites are hard.

But if flushed files keep piling up, finding a page's history means looking through many files. So the Pageserver runs compaction, reorganizing files by key range.

![Reorganizing delta layers written in LSN order by key range](/images/writings/lakebase-storage/en/compaction.png)

*Figure 4: Compaction, conceptually. If each of the three files on the left contains pages A to C, splitting them by key range as on the right reduces the candidates for page A. In practice, the split depends on things like file size.*

In this figure, the candidate files for page A's history drop from three to one. The number of deltas stays the same. Delta compaction and creating new images have different effects:

| Operation | What it mainly reduces |
| --- | --- |
| Delta compaction | Number of files consulted on a read (read amplification) |
| Creating images | Amount of redo needed to rebuild a page |

The Layer Map keeps track of which layers exist, and reads look up the layers that contain the target page key and LSN through it. The LSM tree here manages history in storage. It doesn't replace the B-trees used for SQL lookups.

Neon's public [Pageserver Storage Design](https://github.com/neondatabase/neon/blob/main/docs/pageserver-storage.md) describes the file lifecycle and key ranges. Parts of that document cover older designs, so I stick to the basic ideas here.

## Experiment: How Often Should Images Be Created?

Reading this far, I wondered whether creating images more often is always better. I built a toy page store in Python to see how image frequency changes storage size and the work needed at read time.

### Setup

I take one 8 KB page and overwrite a randomly chosen 8-byte region 4,096 times. Then I do 1,024 historical reads at LSNs drawn uniformly from 0 to 4096. The random seed is fixed at 20261202.

Every strategy must be able to read any past version. A strategy that only overwrites the current page uses little storage but can't return past states, so it isn't part of this comparison.

| Strategy | What it stores |
| --- | --- |
| Image only | The full page on every update |
| Delta only | An initial image and every change record |
| Image + Delta | Every change record, plus an image every 16 / 64 / 256 / 1024 updates |

An image is 8,200 bytes: an 8-byte LSN plus the page. A delta is 20 bytes: an 8-byte LSN, a 4-byte offset, and 8 bytes of new data. This is not the real Postgres WAL format.

The core of the implementation looks like this:

```python
from bisect import bisect_right

# Core of VersionStore.get_page (simplified)
i = bisect_right(self.image_lsns, lsn) - 1
base = self.image_lsns[i]
page = bytearray(self.images[i][IMAGE_HEADER.size:])

for record in self.deltas[base:lsn]:
    redo(page, record)
```

It binary-searches for the latest image, then applies the changes after it in order. The full code is in [pageserver.py](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/lakebase-pageserver/pageserver.py). It's a one-page model that uses consecutive integers as LSNs. It doesn't reproduce the real Pageserver's layer map, file I/O, concurrency, or PostgreSQL's WAL redo.

Every read result was compared byte for byte with a separate reference implementation that keeps all versions. I checked all six strategies on the 1,024 random reads, plus the initial version, the latest version, and the image boundaries.

### Result 1: Storage

![Storage size by strategy and image interval](/images/writings/lakebase-storage/storage-cost.png)

*Figure 5: Total bytes of retained binary data. The vertical axis is log scale. Python object overhead, file metadata, and compression are not included.*

| Strategy | Storage (MiB) | Mean redo | p99 redo |
| --- | ---: | ---: | ---: |
| Image only | 32.04 | 0 | 0 |
| Image + Delta (16) | 2.09 | 7.48 | 15 |
| Image + Delta (64) | 0.59 | 31.43 | 63 |
| Image + Delta (256) | 0.21 | 129.37 | 253 |
| Image + Delta (1024) | 0.12 | 521.87 | 1007 |
| Delta only | 0.09 | 2076.87 | 4051 |

*Table: Results. p99 uses the nearest-rank method. Raw data: [results.csv](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/lakebase-pageserver/results.csv).*

Creating an image on every update needs about 32 MiB. Creating one only every 64 updates brings that down to about 0.59 MiB, roughly 1/55 of the original.

The reason is simple: a 20-byte delta describes an 8-byte change, while an image takes 8,200 bytes. Storing the whole page for every small change is very wasteful.

### Result 2: Redo Needed per Read

![Mean and p99 redo count by strategy and image interval](/images/writings/lakebase-storage/replay-cost.png)

*Figure 6: Redo records per historical read. The vertical axis is symlog: linear near zero and logarithmic elsewhere.*

Delta only uses the least storage, but reading a page at a random point required applying about 2,077 deltas on average. With an image every 64 updates, the average is about 31, roughly 1/66 as many redo operations.

In this experiment, with N updates, image interval k, image size P bytes, and delta size D bytes, the storage for Image + Delta is:

```text
storage S(k) = (1 + ⌊N ÷ k⌋) × P + N × D
```

If read points are uniformly distributed within each interval, the mean redo count is about (k − 1) ÷ 2 and the maximum is k − 1. Because the number of reads is finite, the observed mean differs slightly from the theory.

More images mean less work at read time. But they also add storage, plus the write and compute cost of creating the images. In other words, this is a design choice about **how much page state to materialize ahead of time, and how much work to leave for read time**.

Note that I measured bytes and redo record counts, not latency. The cost of a single redo depends on the kind of WAL record, and I didn't account for I/O, compression, or caching. This is not a reproduction of Lakebase's performance, but a model that isolates a design trade-off.

## Even After a Cache Miss, S3 Isn't the Next Stop

The Pageserver described so far is about efficiently building pages from history. But compute doesn't need to ask the Pageserver for every page.

![Cache hierarchy across Compute and the Pageserver](/images/writings/lakebase-storage/en/cache-hierarchy.png)

*Figure 7: Lakebase's read path. When a level doesn't have the data, the request moves to the next level.*

Besides Shared Buffers in memory, compute can have a Local File Cache (LFC) on local NVMe. If neither has the page, compute asks the Pageserver over the network. If the Pageserver holds the needed layers on its own NVMe, it can return the page from them. Otherwise, it fetches them from object storage.

In [Built on object storage, served from cache](https://www.databricks.com/blog/built-object-storage-served-cache), published on November 17, 2026, Databricks reports these observations from part of its production fleet:

| Read path | Observed (approx.) |
| --- | ---: |
| Served within compute | 1.1 billion page accesses/s (99.46%) |
| Pageserver local NVMe | 6 million reads/s (about 0.54%) |
| Object storage | 39 requests/s |

These are fleet-wide totals, not the performance of a single instance. Also, page accesses and object storage requests are measured in different units, so you can't treat the three numbers as probabilities over the same denominator.

What I found interesting is that the same post also looks at the cost of page reconstruction in the Pageserver. Aggregated over us-east-1 from October 13 to 19, 2026, the p90 number of deltas applied per `GetPage` was under 1, and p99 was about 6 after a change that creates images more eagerly. As the experiment showed, creating images avoids long redo chains.

So the speed doesn't come from caching alone. Even past the cache, the system keeps page reconstruction from growing too expensive.

### It Reminded Me of "Don't Trust the OS"

The CMU lecture on buffer pools covered double buffering, where the OS and the DBMS both cache the same page, and the problem of the OS choosing which pages to evict without knowing what the queries mean.

In Lakebase, reads from the Pageserver take a different path from normal file reads and don't go through the OS page cache. Also, Shared Buffers can't be resized while running, so the LFC was added as a cache whose size can change as compute scales up and down.

But adding cache levels isn't automatically optimal. In [Improving Lakebase Postgres Compute Cache, Part 1](https://neon.com/blog/improving-lakebase-compute-cache-part-1), published in September 2026, Neon describes disabling the LFC on some large fixed-size computes and giving 75% of DRAM to Shared Buffers.

If you can fit more of the working set in the faster level, there's no reason to pass through another level. This connects to the cache management I looked at in the previous article.

## When Does This Design Lose?

How much the cache helps depends on the workload. When compute that was just stopped starts up again, or when you branch from old history, the data you need may not be local. Workloads whose working set is much larger than the cache also do more reads over the network.

Even with a small average, a query that requests many pages is more likely to hit a slow access. This matters especially for B-tree traversal and similar work, where you can't read the next page until you have the previous one. You need to look at p95 and p99 query latency, not just the average cache hit rate.

Sharing the storage layer isolates CPU and buffer pools between computes, but load can contend at the Pageserver or on the network. Compaction also adds writes, and keeping old history costs storage.

For systems where local storage gives enough performance and is easy to operate, traditional Postgres, with its simpler setup and fewer network dependencies, may be the better choice. I think Lakebase's benefits grow as you actually need operations like adding read replicas, stopping and resuming compute, and branching.

## Final Thoughts

Listening to database lectures, I had thought of pages as things stored on disk, and the buffer pool as the place that holds some of them in memory.

Looking into Lakebase, I found that even with the same Postgres pages, the storage side represents them differently, as a combination of pages and change history. What I found interesting is that you can change the storage design entirely, as long as compute gets the pages it needs.

What lies beyond a cache miss doesn't have to be the data file itself. It can be a storage engine that assembles data from history.

Separating storage isn't the goal in itself. What do you want to achieve by handling storage and compute independently, and how do you keep the costs that come with it in check? What I learned from Lakebase's design is that you need to think about both together.

### References

- CMU, [15-445/645 Intro to Database Systems, Fall 2025](https://15445.courses.cs.cmu.edu/fall2025/schedule.html). Lectures on database storage, memory management, and log-structured storage.
- PostgreSQL, [Database Page Layout](https://www.postgresql.org/docs/current/storage-page-layout.html), [Resource Consumption](https://www.postgresql.org/docs/current/runtime-config-resource.html), [Write-Ahead Logging](https://www.postgresql.org/docs/current/wal-intro.html).
- Databricks, [Object Storage + WAL: Lakebase Postgres for the agentic era](https://www.databricks.com/blog/object-storage-wal-lakebase-postgres-agentic-era), 2026-08-27.
- Databricks, [Built on object storage, served from cache](https://www.databricks.com/blog/built-object-storage-served-cache), 2026-11-17.
- Databricks, [Rethinking read replicas for the lakebase architecture](https://www.databricks.com/blog/rethinking-read-replicas-lakebase-architecture), 2026-11-26.
- Neon, [Pageserver Storage Design](https://github.com/neondatabase/neon/blob/main/docs/pageserver-storage.md).
- Neon, [Improving Lakebase Postgres Compute Cache on Neon, Part 1](https://neon.com/blog/improving-lakebase-compute-cache-part-1), 2026-09-09.
- AWS, [Amazon S3 performance guidelines](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance-guidelines.html).
