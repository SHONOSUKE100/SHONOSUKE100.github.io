---
title: "What Lies Beyond a Cache Miss: Inside Lakebase's Storage Design"
locale: en
description: "Why doesn't Postgres get slow when it gives up its local disk? I follow storage disaggregation, the WAL, and page reconstruction, build a toy page store in Python, and check the results on the real Neon."
publishedAt: 2026-12-02
category: "engineering-systems"
tags: ["database", "storage", "cache"]
draft: false
coverId: "lakebase-layers"
---

## Introduction

A while ago I wrote [LRU vs. LFU vs. ARC: Which One Wins on Hit Rate?](/writing/buffer-pool-arc/). In it, I implemented cache replacement policies and compared which pages to keep in limited memory.

After that, I went to [Data + AI World Tour Tokyo 2026](/writing/data-ai-world-tour-tokyo-2026/) and heard about Lakebase, the Postgres offered by Databricks. Lakebase separates compute from storage and uses object storage such as S3 as the foundation for durability.

That struck me as a little odd. In CMU's database course, the question of how to reduce disk access comes up again and again. Yet Lakebase deliberately builds on storage that is even slower to access than a local disk.

The last article was about what to keep in the cache. This time I want to go one step further and, using Lakebase's design as a guide, look at what happens when the page you want isn't in the cache.

Here is the conclusion up front:

> The place where data is stored durably and the place where data is read quickly don't have to be the same. But separating them means rethinking not only the cache, but also how writes work and how pages are stored.

Lakebase also has a story around LTAP (combining row and columnar formats), but this article focuses on the OLTP storage underneath it.

## Where Does a Database Usually Read Data From?

First, let's look at how a regular Postgres reads data.

Postgres manages tables and indexes in fixed-size units called pages. The default page size is 8 KB. If the page you need is already in the buffer pool in memory (`shared_buffers` in Postgres), there's no need to go to disk.

A typical Postgres doesn't rely on the buffer pool alone, though; it also uses the OS page cache. Simplified, the read path looks like this:

```text
Query Executor
    ↓
Shared Buffers      ← managed by Postgres
    ↓ miss
OS Page Cache       ← managed by the OS
    ↓ miss
Data File (SSD)
```

The average time per read then depends on the hit rate. The model in the previous article assumed 0.1 µs for a read from memory and 100 µs for a read from SSD. With hit rate h, the average time is:

```text
average time = h × T_hit + (1 − h) × T_miss
```

What if a miss went to remote storage at 10 ms instead of an SSD at 100 µs? Even at the same 99% hit rate, the average jumps from about 1.1 µs to about 100.1 µs. These numbers are assumptions for illustration, not measurements of Postgres or Lakebase, but the point stands.

In other words, having a cache in front doesn't mean the storage behind it can be slow.

## Why Separate Storage Anyway?

Lakebase separates storage anyway because the benefits are worth it. Before getting to them, let's be clear about what Lakebase is for.

Lakebase is an OLTP database for applications. You use it for things like registering orders, fetching user information, or serving recommendations computed on the analytics platform back to an app. It is not a drop-in replacement for analytics engines that scan large amounts of data.

For workloads like these, what does separating storage change? Let's take read replicas as an example.

Say you have a 1 TB database. Writes are keeping up fine, but read requests have grown, and you want to add two more servers for reads.

With traditional Postgres physical replication, each replica has its own data files and applies the WAL it receives from the primary. You only wanted more CPU and memory for reads, but you also need another copy of the data files.

![Traditional physical replication versus shared storage](/images/writings/lakebase-storage/en/replicas.svg)

*Figure 1: Adding two read replicas to a 1 TB database, conceptually. Replication inside the storage for fault tolerance, history, and similar details are not shown.*

In Lakebase, on the other hand, durable storage is a service independent of compute. You start another compute that fetches the pages it needs from the same storage, which adds read capacity without copying the whole database. Databricks' [post on read replicas](https://www.databricks.com/blog/rethinking-read-replicas-lakebase-architecture) explains this design in detail.

Because compute holds no data, the same idea makes it easier to stop idle compute (scale to zero) or restart failed compute on another machine. Combined with storage that can look up history, it also enables branching: creating a new database from a point in the past.

Two points are easy to misread, though. First, "distributed" here doesn't mean splitting one SQL query across several computes; read replicas just spread different queries over separate computes. Second, adding replicas doesn't add to the primary's write capacity.

Separating storage from compute isn't unique to Lakebase, either. Regular Postgres can use network block storage such as EBS and swap out its compute. What sets Lakebase apart is that it doesn't just separate them physically, but adds a storage layer built for databases that understands page versions.

Why does it need a dedicated storage layer? Because simply using object storage in place of a disk doesn't work.

## Just Swapping the Local Disk for S3 Doesn't Work

With data files on a local file system, you can read and write the range that holds a given page. For example, you can overwrite just one 8 KB page at some position in a file.

Ordinary object storage, however, isn't a block device made for partial overwrites like that. You can read part of an object with a range GET, but updates generally mean creating or replacing an object. And every access goes over the network.

| | Files on a local SSD | Object storage |
| --- | --- | --- |
| Access | Local I/O | Over the network |
| Overwriting a small range | Possible | Not possible for ordinary objects |
| Capacity and durability | Depends on the machine and setup | Provided by the storage service |

So you can't just put Postgres data files on S3. You have to change how the database reads and writes in the first place.

Lakebase does this by treating reads and writes asymmetrically:

- Writes: instead of overwriting pages, send a log of changes.
- Reads: ask for "this page as of that point in time."

Let's start with the write side.

## Treating Writes as WAL

### Why Do We Need a WAL?

Sending a log of changes isn't something Lakebase invented. Postgres already uses a log called the WAL, so let's first see why a log is needed.

When a page in the buffer pool is modified, the page in memory temporarily differs from the page in storage. Such a page is called a dirty page.

Say you change a record's balance from 1000 to 1500. If the system crashes while the modified page exists only in memory, the change is lost.

The straightforward fix is to write every modified page to disk on each commit. But that causes random I/O across many pages, and you would still need a separate mechanism to update several pages atomically.

Instead, Postgres uses WAL (write-ahead logging). It records a log that can restore the changes, and makes the WAL for a page durable before the data page itself. With normal synchronous commit, it can report success once the WAL up to the commit record is durable. The data pages don't need to be written at commit time.

Even after a crash, replaying the log restores changes that hadn't reached the data files. This is called redo. Because the WAL is append-only, it's easier to batch I/O than writing out modified pages one by one.

By the way, the WAL stores binary change records about pages and transactions, not SQL statements. An LSN (log sequence number) marks a position in the WAL stream. Below I use integers for simplicity, but a real LSN is a byte position in the log.

### Safekeepers and the Pageserver

Lakebase changes where this WAL goes. Instead of writing the WAL produced by compute to a local disk, it sends it to a service called the Safekeepers. There are several Safekeepers, and once a majority (quorum) of them acknowledge the WAL, the commit is complete.

That takes care of durability for writes. But storing the WAL alone isn't enough to run queries. The Postgres executor wants 8 KB pages, not a list of log records.

So there's a Pageserver that receives the WAL and assembles pages as of the requested point in time. The overall picture looks like this:

![How Lakebase's Compute, Safekeepers, Pageserver, and object storage relate](/images/writings/lakebase-storage/en/architecture.svg)

*Figure 2: Lakebase's read and write paths. Streaming WAL from the Safekeepers and writing out to long-term storage happen independently of the commit response.*

Thanks to this setup, a commit never waits for object storage. The cost of network round trips and waiting for a majority of Safekeepers remains, though. Compared with syncing only to a local SSD, you need to account for that extra latency.

For details, I referred to the [official Postgres documentation on WAL](https://www.postgresql.org/docs/current/wal-intro.html) and [Object Storage + WAL](https://www.databricks.com/blog/object-storage-wal-lakebase-postgres-agentic-era).

## How Are Pages Rebuilt?

Writes can now arrive as a log. So when a read comes in, how is a page assembled from that log? This is the part I was most curious about: what's inside the Pageserver.

### Image Layers and Delta Layers

The WAL is ordered by when changes happened. Page A changes, then page B, then page A again: changes to many pages are mixed together.

That makes per-page reads awkward, so the log must be made searchable per page. The Pageserver identifies data by page key and LSN, and stores it mainly as two kinds of files:

| File | What it stores |
| --- | --- |
| Image layer | The full state of the pages in a key range at a specific LSN |
| Delta layer | Change records (WAL records or page images) within a key range and LSN range |

Let's take a concrete example. Say page A is 1000 at LSN 100, then changes by +500 at 110, +300 at 130, and +200 at 160. If a new image is created at LSN 140, a request for the state at LSN 170 only needs to apply the one change at 160.

![Rebuilding a page from an image and deltas](/images/writings/lakebase-storage/en/reconstruction.svg)

*Figure 3: Applying deltas on top of an image. The additions are only for illustration; in reality, physical page changes are replayed.*

In other words, `GetPage(PageKey, LSN)` collects the history it needs going backward from the requested LSN, and once it finds an image to start from, applies the collected changes from oldest to newest.

This shows how images and deltas share the work. When changes are small, storing them as deltas saves space compared with storing a full page every time. But with nothing but deltas, every read would have to apply a huge number of changes. Creating an image now and then keeps that cost down.

### Why an LSM Tree?

So how are these files created and kept tidy? This reminded me of log-structured storage from the CMU course. The design there was to write changes to new files instead of randomly rewriting existing ones, and to tidy up later. The Pageserver uses a similar idea.

It accumulates incoming WAL, and when enough has built up, writes it out as a new delta layer (flush). Layer files, once created, are not modified, which is exactly why they fit well with object storage, where partial overwrites are hard.

But if flushed files keep piling up, finding a page's history means looking through many files. So the Pageserver runs compaction, reorganizing files by key range.

![Reorganizing delta layers written in LSN order by key range](/images/writings/lakebase-storage/en/compaction.svg)

*Figure 4: Compaction, conceptually. If each of the three files on the left contains pages A to C, splitting them by key range as on the right reduces the candidates for page A. In practice, the split depends on things like file size.*

In this figure, the candidate files for page A's history drop from three to one. Note, though, that the number of deltas stays the same. Compaction reduces the number of files to read; creating images reduces the number of changes to apply. They solve different problems:

| Operation | What it mainly reduces |
| --- | --- |
| Delta compaction | Number of files consulted on a read (read amplification) |
| Creating images | Amount of redo needed to rebuild a page |

The Layer Map keeps track of which layers exist, and reads look up the layers that contain the target page key and LSN through it. The LSM tree here manages history in storage. It doesn't replace the B-trees used for SQL lookups.

For more on the file lifecycle and key ranges, see Neon's public [Pageserver Storage Design](https://github.com/neondatabase/neon/blob/main/docs/pageserver-storage.md) Parts of that document cover older designs, so I've only covered the basic ideas here.

## Experiment: How Often Should Images Be Created?

This raises a question: is creating images more often always better? More images make reads easier, but they should also mean more data to store. To find out, I built a toy page store in Python to see how image frequency changes storage size and the work needed at read time.

### Setup

I take one 8 KB page and overwrite a randomly chosen 8-byte region 4,096 times. Then I do 1,024 historical reads at LSNs drawn uniformly from 0 to 4096. The random seed is fixed at 20261202.

These are the strategies I compared. To keep the comparison fair, every strategy must be able to read any past version. A strategy that only overwrites the current page uses little storage but can't return past states, so it isn't part of this comparison.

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

It binary-searches for the newest image at or before the requested LSN, then applies the changes after it in order. The full code is in [pageserver.py](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/lakebase-pageserver/pageserver.py). It's a one-page model that uses consecutive integers as LSNs. It doesn't reproduce the real Pageserver's layer map, file I/O, concurrency, or PostgreSQL's WAL redo.

To check correctness, every read result was compared byte for byte with a separate reference implementation that keeps all versions. I checked all six strategies on the 1,024 random reads, plus the initial version, the latest version, and the image boundaries.

### Result 1: Storage

Let's start with storage.

![Storage size by strategy and image interval](/images/writings/lakebase-storage/en/storage-cost.svg)

*Figure 5: Total bytes of retained binary data. The horizontal axis is log scale. Python object overhead, file metadata, and compression are not included.*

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

On the other hand, fewer images mean more work per read. The next figure compares how many deltas each read had to apply.

![Mean and p99 redo count by strategy and image interval](/images/writings/lakebase-storage/en/replay-cost.svg)

*Figure 6: Redo records per historical read. The horizontal axis is log scale; Image only always needs 0.*

Delta only, which used the least storage, reading a page at a random point had to apply about 2,077 deltas on average. With an image every 64 updates, the average is about 31, roughly 1/66 as many redo operations.

A simple formula explains this. With N updates, image interval k, image size P bytes, and delta size D bytes, the storage for Image + Delta is:

```text
storage S(k) = (1 + ⌊N ÷ k⌋) × P + N × D
```

If read points are uniformly distributed within each interval, the mean redo count is about (k − 1) ÷ 2 and the maximum is k − 1. Because the number of reads is finite, the observed mean differs slightly from the theory.

To sum up, more images mean less work at read time, but they also add storage, plus the write and compute cost of creating the images. In other words, this is a design choice about **how much page state to materialize ahead of time, and how much work to leave for read time**.

That said, I measured bytes and redo record counts, not latency. The cost of a single redo depends on the kind of WAL record, and I didn't account for I/O, compression, or caching. This is not a reproduction of Lakebase's performance, but a model that isolates a design trade-off.

## Checking With the Real Neon

Still, the experiment so far is a model that follows rules I made up, so most of its results can be calculated from formulas. What does the real Pageserver do? Lakebase's storage is based on Neon's technology, and Neon is open source. So I built Neon on my Mac, ran it, and asked the same question.

### When Does the Real Pageserver Create Images?

First, I read the [source code](https://github.com/neondatabase/neon/blob/fa504217c61bbcaf5c512d75830564541f917f8f/pageserver/src/tenant/timeline.rs) to find out when images are created. The real Pageserver doesn't create images at a fixed interval like my experiment did. For each key range, it counts the delta layers stacked on top of the last image, and when that count reaches `image_creation_threshold`, it creates a new image as part of compaction. The default is 3.

The Pageserver also records the number of deltas applied per `GetPage` in a metric called `pageserver_deltas_per_read_global`. The Databricks post I cover later reports p90 and p99 for this same kind of number. With these two, I could measure on the real thing how changing image creation affects the work at read time.

### How I Measured

I tried four values of `image_creation_threshold`: 1, 3 (the default), 10, and 1000. For each one:

1. Create a 1-million-row table with pgbench
2. Update rows chosen from a Zipf distribution 200,000 times, so updates concentrate on some rows
3. Wait for compaction to settle
4. Restart compute to empty its caches, then run 20,000 queries that read one row by primary key, choosing rows either uniformly or from the Zipf distribution

Reading with Zipf focuses on the rows that received the most updates. Compute ran with 1 MB of `shared_buffers` and no LFC, so almost every read became a `GetPage` to the Pageserver. There was one Pageserver and one Safekeeper, and a local directory stood in for object storage.

### Results

![Deltas applied and image storage by threshold](/images/writings/lakebase-storage/en/neon-threshold.svg)

*Figure 7: Results of changing `image_creation_threshold` in Neon. Left: mean deltas applied per `GetPage` for skewed reads. Right: image layer storage.*

| Threshold | Mean deltas applied (uniform / skewed) | Skewed p99 | Read TPS (uniform / skewed) | Image storage |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0 / 0 | 0 | 7,257 / 15,548 | 51.8 MiB |
| 3 (default) | 0 / 0 | 0 | 7,204 / 15,780 | 22.8 MiB |
| 10 | 3.9 / 56.7 | over 256 | 5,968 / 9,967 | 3.8 MiB |
| 1000 | 4.0 / 36.1 | over 256 | 6,548 / 11,992 | 3.8 MiB |

*Table: Results on Neon. Deltas take about 300 MiB in every case. p99 is only known to the Pageserver's histogram buckets (0, 1, 2, 4, …, 256). Raw data: [GitHub](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/lakebase-neon).*

With thresholds 1 and 3, both kinds of reads applied no deltas at all. Images were created after the writes stopped, so the latest pages were already in images.

With thresholds 10 and 1000, on the other hand, this amount of writing never triggered a new image. As a result, skewed reads applied 36 to 57 deltas per `GetPage` on average, and p99 went over 256. Read throughput was also about 10,000 to 12,000 TPS, 20 to 40% lower than the roughly 15,000 with images. Uniform reads, however, applied only about 4 deltas on average, and the TPS difference was small.

This is what the Python experiment couldn't show. Long delta chains build up only on pages that receive many updates. So image creation matters less for the average than for the slow tail (p99) when reading frequently updated pages.

The cost showed up too. Image storage grew to 22.8 MiB at threshold 3 and 51.8 MiB at threshold 1. With about 300 MiB of deltas, that's roughly 7% and 17% more in total. Since read performance at thresholds 1 and 3 was about the same, the default of 3 struck a good balance between storage and read work under these conditions.

There are caveats, though. This ran Neon's open-source version on a single Mac; it isn't the performance of Databricks' production Lakebase. Caches were deliberately disabled, so far more reads went to the Pageserver than in practice. Reads also ran after writes had stopped. In production, where reads and writes happen at the same time, deltas keep stacking up after an image is created, so the count isn't zero. Databricks' production observations, which I cover later, of p90 under 1 and p99 around 6 come from that kind of state. Finally, each condition ran once, and TPS numbers are from my machine. I treat small differences, like the one between thresholds 10 and 1000, as noise.

The experiment script and results are on [GitHub](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/lakebase-neon). The README also covers what tripped me up when building on a Mac.

## Even After a Cache Miss, S3 Isn't the Next Stop

So far we've seen how the Pageserver assembles pages from history. But compute doesn't go to the Pageserver every time it needs a page. A real read passes through several cache levels in turn.

![Cache hierarchy across Compute and the Pageserver](/images/writings/lakebase-storage/en/cache-hierarchy.svg)

*Figure 8: Lakebase's read path. When a level doesn't have the data, the request moves to the next level.*

Besides Shared Buffers in memory, compute can have a Local File Cache (LFC) on local NVMe. If neither has the page, compute asks the Pageserver over the network. If the Pageserver holds the needed layers on its own NVMe, it can return the page from them. Otherwise, it fetches them from object storage.

So where are pages actually found? In [Built on object storage, served from cache](https://www.databricks.com/blog/built-object-storage-served-cache), published on November 17, 2026, Databricks reports these observations from part of its production fleet:

| Read path | Observed (approx.) |
| --- | ---: |
| Served within compute | 1.1 billion page accesses/s (99.46%) |
| Pageserver local NVMe | 6 million reads/s (about 0.54%) |
| Object storage | 39 requests/s |

Almost every read is served inside compute, and very few reach object storage. Note, though, that these are fleet-wide totals, not the performance of a single instance. Also, page accesses and object storage requests are measured in different units, so you can't treat the three numbers as probabilities over the same denominator.

Even more interesting, the same post also looks at the cost of page reconstruction in the Pageserver. Aggregated over us-east-1 from October 13 to 19, 2026, the p90 number of deltas applied per `GetPage` was under 1, and p99 was about 6 after a change that creates images more eagerly. As the experiment showed, creating images regularly avoids long redo chains.

So Lakebase's speed doesn't come from caching alone. Even past the cache, the system keeps page reconstruction from growing too expensive.

### It Reminded Me of "Don't Trust the OS"

Looking into these cache levels reminded me of the CMU lecture on buffer pools. It covered double buffering, where the OS and the DBMS both cache the same page, and the problem of the OS choosing which pages to evict without knowing what the queries mean.

In Lakebase, reads from the Pageserver take a different path from normal file reads and don't go through the OS page cache. On top of that, Shared Buffers can't be resized while running, so the LFC was added as a cache whose size can change as compute scales up and down.

Still, more cache levels aren't automatically better. In [Improving Lakebase Postgres Compute Cache, Part 1](https://neon.com/blog/improving-lakebase-compute-cache-part-1), published in September 2026, Neon describes disabling the LFC on some large fixed-size computes and giving 75% of DRAM to Shared Buffers.

If more of the working set fits in the faster level, there's no reason to go through another one. Deciding what to keep where ties back to the cache management in the previous article.

## When Does This Design Lose?

So far I've focused on the strengths, but this design has weak spots too.

First, how much the cache helps depends on the workload. When compute that was just stopped starts up again, or when you branch from old history, the data you need may not be local. Workloads whose working set is much larger than the cache also do more reads over the network.

Also, even with a small average wait, a query that requests many pages is more likely to hit a slow access. This matters especially for B-tree traversal and similar work, where you can't read the next page until you have the previous one. That's why you need to look at p95 and p99 query latency, not just the average cache hit rate.

Furthermore, sharing the storage layer isolates CPU and buffer pools between computes, but load can contend at the Pageserver or on the network. Compaction also adds writes, and keeping old history costs storage.

Given all this, for systems where local storage gives enough performance and is easy to operate, traditional Postgres, with its simpler setup and fewer network dependencies, may be the better choice. I think Lakebase's benefits grow as you actually need operations like adding read replicas, stopping and resuming compute, and branching.

## Final Thoughts

Listening to database lectures, I had thought of pages as things stored on disk, and the buffer pool as the place that holds some of them in memory.

In Lakebase, though, pages that look the same to compute are stored in a completely different form, as a combination of pages and change history. As long as compute gets the pages it needs, the storage can be built very differently. That's what I found interesting.

What lies beyond a cache miss doesn't have to be the data file itself. It can be a storage engine that assembles data from history.

Still, separating storage isn't the goal in itself. What do you want to achieve by handling storage and compute independently, and how do you keep the costs that come with it in check? What I learned from Lakebase's design is that you need to think about both together.

### References

- CMU, [15-445/645 Intro to Database Systems, Fall 2025](https://15445.courses.cs.cmu.edu/fall2025/schedule.html). Lectures on database storage, memory management, and log-structured storage.
- PostgreSQL, [Database Page Layout](https://www.postgresql.org/docs/current/storage-page-layout.html), [Resource Consumption](https://www.postgresql.org/docs/current/runtime-config-resource.html), [Write-Ahead Logging](https://www.postgresql.org/docs/current/wal-intro.html).
- Databricks, [Object Storage + WAL: Lakebase Postgres for the agentic era](https://www.databricks.com/blog/object-storage-wal-lakebase-postgres-agentic-era), 2026-08-27.
- Databricks, [Built on object storage, served from cache](https://www.databricks.com/blog/built-object-storage-served-cache), 2026-11-17.
- Databricks, [Rethinking read replicas for the lakebase architecture](https://www.databricks.com/blog/rethinking-read-replicas-lakebase-architecture), 2026-11-26.
- Neon, [Pageserver Storage Design](https://github.com/neondatabase/neon/blob/main/docs/pageserver-storage.md).
- Neon, [Improving Lakebase Postgres Compute Cache on Neon, Part 1](https://neon.com/blog/improving-lakebase-compute-cache-part-1), 2026-09-09.
- AWS, [Amazon S3 performance guidelines](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance-guidelines.html).
