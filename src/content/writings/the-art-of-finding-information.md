---
title: "The Art of Finding Information: From Libraries to Database Indexes"
locale: en
description: "How do we find what we need without examining everything? From library catalogs and book indexes to B+Trees, inverted indexes, and vector search, I look at how the properties of information shape the way we design access methods."
publishedAt: 2026-12-12
category: "engineering-systems"
tags: ["database", "indexing", "information-retrieval"]
draft: false
---

## Finding Information

After working through the B+Tree assignment in BusTub for CMU's 15-445/645, I kept coming back to a question that sits a step before any particular data structure:

**To find what you need in a huge amount of information, what should you organize in advance?**

A library may hold millions of books, but nobody walks every shelf to find one. If you know the ISBN, the catalog takes you to a single copy. If you know the author, you browse in name order. If you have a topic, you start from the subject classification. And a book's index lets you jump straight to the pages where a term appears.

![Five access paths, ISBN, author, subject, keywords, and similarity, all leading into the same collection](/images/writings/the-art-of-finding-information/en/access-paths.svg)

*Figure 1: Five ways into the same collection*

Library and information science has long treated this as its own problem: **classification** (arranging materials by a scheme), **cataloging** (describing the author, title, and other details that identify an item), **indexing** (creating access points from terms and subjects), and **authority control** (reconciling variant spellings and people with the same name so access points stay consistent). The IFLA Library Reference Model lists, among its user tasks, **Find**, gathering resources by searching on some criteria, and **Explore**, discovering resources through their relationships.

In my [previous article](/writing/buffer-pool-arc/), I looked at which pages a database should keep in limited memory. A buffer pool makes reading a needed page cheaper. An index works one step earlier: it reduces how many pages you have to read to get what you want.

![A query walks the index to get page ID 42 and then checks whether that page is in the buffer pool. Index pages are read through the buffer pool too](/images/writings/the-art-of-finding-information/en/index-and-buffer-pool.svg)

*Figure 2: An index and the buffer pool. Pages read while walking the index also go through the buffer pool*

The two work together. An index is made of pages too, so the pages you touch on the way down are cached in the buffer pool like any others.

Making access fast means thinking about how people will search later and choosing an organization that fits. So how do databases turn that idea into structures?

## The Principles of Searching

Lectures 07 to 09 of the CMU course cover seven data structures. I'll group them by the property of information each one relies on. This grouping is my own way of explaining them, not a standard taxonomy.

### Equality: Hash Index

When you want one book by its ISBN, you don't care how it relates to any other book. A hash index uses a hash function to compute where a key lives. If the hash function spreads keys well and the table isn't too full, an exact-match lookup takes O(1) on average.

![Three ISBNs hashed into eight slots. Two hash to slot 5 and collide, so one moves to slot 6](/images/writings/the-art-of-finding-information/en/hash-index.svg)

*Figure 3: A hash index. The hash values are illustrative, and slot order has nothing to do with key order*

Different keys can land in the same place, so each slot stores the key as well, and the lookup checks it. Schemes such as linear probing (try the next slot) or extendible hashing (split and grow the table) handle collisions; if collisions pile up, the worst case is O(n). And because hash values don't preserve key order, a hash index can't answer range queries or return keys in order. If exact matches are all you need, you don't pay to keep order. That is the bargain.

### Order: B+Tree and Skip List

Browsing authors alphabetically, or finding every book published from 2020 to 2025, relies on the order of the keys.

A **B+Tree** is a balanced tree that keeps keys sorted, with every leaf at the same depth. Inner nodes hold only **separator keys**; a node with k keys decides which of its k+1 children to follow. The keys and values live in the leaves, which are linked in order.

![A B+Tree with separator 31 at the root, separators 12 and 20, and 40 and 52 in the inner nodes, and six leaves. The path for key 20 is highlighted, and a range scan follows the leaf links](/images/writings/the-art-of-finding-information/en/bplus-tree.svg)

*Figure 4: A B+Tree. A lookup picks a child by separator keys down to a leaf; a range scan then follows the leaf links*

The B+Tree is designed around pages. Make each node one page and it holds hundreds of keys, which keeps the tree very short. With 300 children per node, three levels already narrow things down to 300³, about 27 million possibilities. A range scan descends once to its starting point and then just walks the leaves. The price is maintenance: a full leaf splits on insert, and a node that gets too empty on delete borrows from or merges with a sibling.

A **skip list** stacks thinned-out levels on top of a sorted linked list, choosing randomly how high each key goes (Pugh, 1990). You move far along the upper levels and drop down just before overshooting. Search and insert take expected O(log n), with no rebalancing.

![A three-level skip list. The search moves to 20 on L2, drops through L1 to L0, and reaches 24](/images/writings/the-art-of-finding-information/en/skip-list.svg)

*Figure 5: A skip list. Upper levels hold fewer keys, and a search only moves right or down*

Both are O(log n), yet they need not perform alike. A B+Tree compares many keys packed into one page after a single read. A typical skip list links nodes with pointers, so each step jumps somewhere else in memory, and the pointers cost space. The CMU slides describe skip lists as unfriendly to caches and disks and mostly used in memory. Same complexity, different layout and I/O, different speed.

### Shared Structure: Trie and Radix Tree

Suggesting titles from their first few letters uses the structure inside the keys. A trie reads a key as a sequence of characters, one node per character, so database, data engineering, and data science share the nodes for "data". A **radix tree** merges chains of nodes that don't branch into a single edge.

![In the trie, three keys share the four nodes d, a, t, a. The radix tree merges them into one edge labeled data, then branches into base, engineering, and science](/images/writings/the-art-of-finding-information/en/radix-tree.svg)

*Figure 6: A trie and a radix tree. Common prefixes are shared, and non-branching paths are merged*

The cost of a lookup depends on the key length k, not on how many keys there are: O(k). Memory use depends on the key distribution and how nodes are represented; the Adaptive Radix Tree (ART) switches node layouts by the number of children (Leis et al., 2013). B+Trees can handle prefixes too. PostgreSQL can use a B-tree for `LIKE 'data%'`, but outside the C locale you need an operator class such as `text_pattern_ops`.

### Membership: Inverted Index

When you look for books on a topic, the question is "which books contain this term?" We usually record the opposite direction, from a book to its terms. An inverted index flips it.

![Book-to-term mappings are inverted into term-to-book posting lists. Intersecting database and machine learning leaves Book B](/images/writings/the-art-of-finding-information/en/inverted-index.svg)

*Figure 7: An inverted index. A back-of-book index is also a mapping from terms to locations*

Each term's list of books is a **posting list**. To find books with both database and machine learning, intersect the two lists and you get B. This is exactly the shape of a back-of-book index; the CMU slides note that inverted indexes were originally called concordances, going back to the 1200s. Full-text search adds tokenization, normalization, and ranking on top.

The cost isn't constant. Common terms have long posting lists that take longer to intersect, and updating a document means touching the posting list of every term in it.

### Similarity: IVF and HNSW

Sometimes you don't know any keywords; you just want books like the one in your hand. Here it helps to separate **representation** from **indexing**. An embedding represents information as a vector so that similar things end up close together. IVF and HNSW are ways to find nearby vectors quickly. They don't understand meaning.

Exact nearest-neighbor search computes the distance to every vector. It's correct but grows with the data, so we often accept a few misses in exchange for speed: approximate nearest-neighbor (ANN) search.

![Top, IVF splits space into five cells and scans only the two nearest the query, missing a closest point in another cell. Bottom, HNSW moves greedily from a sparse upper layer to the dense bottom layer](/images/writings/the-art-of-finding-information/en/vector-search.svg)

*Figure 8: IVF and HNSW, schematic only, not real embeddings. For simplicity, HNSW is shown taking one greedy step at a time on each layer*

**IVF** clusters the vectors, splitting space into cells, and keeps a list of member vectors for each centroid. That mapping is itself an inverted index. A search scans only the cells near the query. Scanning more cells misses less and costs more, and as Figure 8 shows, a closest point just across a boundary can be missed. It resembles a library classification, but a subject scheme is a human-defined body of knowledge, while IVF's cells come from distance-based clustering and depend on how the data is distributed.

**HNSW** stores neighbor relationships between vectors as a graph (Malkov and Yashunin). It gets close on sparse upper layers and refines on the dense bottom one. It's a bit like following references from one book to the next, but an HNSW edge is not a citation or a knowledge-graph relation; it only means two vectors are close. The paper reports logarithmic scaling, but that depends on the data and parameters, so O(log n) is not guaranteed. The main costs are build time and memory.

### Putting the Five Together

| Property | Method | Good at | Main cost |
| --- | --- | --- | --- |
| Equality | Hash | Exact match | No order, collision handling |
| Order | B+Tree | Exact, range, ordered scans | Splits and merges to keep the shape |
| Order | Skip list | Exact, range (mostly in memory) | Pointer overhead, poor locality |
| Shared structure | Radix tree | Exact, prefix | Depends on key distribution and node layout |
| Membership | Inverted index | Term search, set operations | Maintaining and storing posting lists |
| Similarity | IVF | Approximate nearest neighbors | Clustering, missed neighbors |
| Similarity | HNSW | Approximate nearest neighbors | Memory, build time |

The same lectures also cover filters such as Bloom filters. They cheaply answer "definitely not here" to rule out candidates, which is a different job from telling you where the data is.

## The Cost of Searching

The last column of that table is what Athanassoulis and colleagues generalized in "Designing Access Methods: The RUM Conjecture" (2016). They describe an access method's overheads along three axes: **Read** (extra data read to get what you need), **Update** (data physically rewritten per logical update), and **Memory** (auxiliary data stored on top of the base data). Their conjecture is that bounding two of these sets a lower bound on the third. As the name says, it's a conjecture, not a proven law. I find it most useful as a frame for thinking about design trade-offs.

Approximate search adds a fourth axis, **Accuracy**, which is not part of the original paper; I'm adding it here. Ignoring ties, Recall@k can be written as:

![Recall@k is the number of items in both the exact top k and the approximate top k, divided by k. With k = 5 the lists share four items, so Recall@5 = 4 / 5 = 0.8](/images/writings/the-art-of-finding-information/en/recall-at-k.svg)

*Figure 9: Recall@k, defined and worked out. Differences in rank order don't count*

This is not the recall of information retrieval. ANN recall measures how close you got to the exact distance ranking. IR recall measures how many of the truly relevant documents you found. An index can return the exact nearest neighbors and still give results that don't help a person. The quality of the embedding and the search performance of the index are problems at different layers.

## Indexes in Practice

Let me turn all this into a way of choosing an index. I think it works best in two stages.

![Stage one narrows candidates by query type; stage two decides by RUM, accuracy, data, and workload, including the option of no index](/images/writings/the-art-of-finding-information/en/index-selection.svg)

*Figure 10: Choosing an index in two stages. A framing for this article*

**Stage one narrows the candidates by what the query needs.** In PostgreSQL, exact match points to B-tree or hash; ranges and ordering to B-tree or BRIN; prefixes to a B-tree with the right operator class; full text and JSONB containment to GIN; nearest neighbors to HNSW, IVFFlat, or exact search. If you need ranges, hash is out, however cheap it looks. Skip lists and ART are internal components of engines, like RocksDB's memtable, rather than something you choose.

**Stage two compares what's left on Read, Update, Memory, and, for approximate search, Accuracy.** How much each axis matters depends on the data (size, distribution, physical order) and the workload (how often you read and write, and how selective the queries are). RUM gives you the axes; the workload gives you the answer. Here are four comparisons.

### Case A: B-tree or Hash

For an exact match on an ISBN or member ID, PostgreSQL's first choice is a B-tree. It also handles ranges and sorting, and it's the only type that can enforce uniqueness. Hash becomes worth comparing when you know you'll only ever need equality. A hash index stores only a 4-byte hash value instead of the key, so the documentation notes it can be much smaller than a B-tree for long keys like URLs or UUIDs. On the other hand, it covers a single column and can't check uniqueness.

Expected O(1) alone doesn't make hash faster. A B-tree's upper pages tend to stay in the buffer pool, and a lookup reaches a leaf in a few pages. The real difference comes from index size, how much of it fits in memory, and the cost of collisions and bucket splits, and you only know it by measuring on your own data.

InnoDB starts from a different place. Each table is a B-tree on the primary key, the clustered index, and secondary indexes carry the primary key. In the `USING` clause of an ordinary index, HASH is available to engines like MEMORY, while InnoDB supports BTREE (FULLTEXT and SPATIAL are created as separate kinds of index). The adaptive hash index is something InnoDB builds internally on its own, and it is off by default in 8.4.

### Case B: B-tree or BRIN

Consider a large table that keeps growing in time order, like loan history or access logs, queried by date range.

![Searching 12 pages of loan records for 3/6 to 3/7. The B-tree points from per-row entries to just two pages; BRIN uses a min and max per four pages, reads four pages, and rechecks them. Without correlation, every page is read](/images/writings/the-art-of-finding-information/en/btree-vs-brin.svg)

*Figure 11: What B-tree and BRIN keep. Page counts and ranges are illustrative*

A B-tree keeps a key and a row location for every row, so it points straight at matching rows. BRIN keeps only a summary, such as the minimum and maximum, for each range of consecutive pages. `pages_per_range` sets the size of that range (128 pages by default); smaller ranges give finer summaries and a bigger index.

```sql
CREATE INDEX ON loans USING brin (loaned_at);  -- optionally WITH (pages_per_range = 32)
```

BRIN is tiny and appends barely touch it. In exchange, it reads every page in each range that overlaps the query and rechecks the rows. It gives up a little Read to save a lot of Memory, which makes it a clear RUM example. The deal only works when values correlate with physical order. Once the order breaks down, every range becomes wide and most pages get read.

### Case C: GIN or No Index

Think of full-text search over book descriptions, or containment queries on JSONB attributes. If you search often, GIN cuts reads dramatically compared with a sequential scan that checks every row. You pay on updates instead; the PostgreSQL documentation says updating a GIN index tends to be slow because of the nature of inverted indexes.

That's what `fastupdate` is for. New entries go into an unsorted pending list and are moved into the main structure on VACUUM or autoanalyze, or when the list exceeds `gin_pending_list_limit`. Updates get faster, but searches also scan the pending list, so they slow down as it grows. If consistent response time matters more, turn fastupdate off. Either way you pay the update cost; the choice is when.

```sql
CREATE INDEX ON books USING gin (to_tsvector('english', description)) WITH (fastupdate = off);
```

If you rarely search and update constantly, not creating an index at all is a legitimate choice.

### Case D: HNSW, IVFFlat, or Exact Search

Consider searching a large document collection for RAG. RAG itself isn't an index; it's a way of having an LLM answer using external information that was retrieved. What we're choosing here is the retrieval part.

pgvector's README describes HNSW as having a better speed-recall trade-off but slower builds and more memory, and IVFFlat as building faster with less memory but with a worse trade-off. HNSW adds edges to its graph on every insert, and raising `ef_construction` improves recall at the cost of build time and insert speed. These are general tendencies; which one is better for you is something to measure on your own data.

With a small collection, exact search without an index may be enough. The same goes when attributes cut the candidates sharply. If a language filter leaves a few thousand documents, narrowing with a B-tree on that column and computing exact distances avoids approximation misses entirely. The pgvector README suggests starting with an index on the filter column.

```sql
CREATE EXTENSION IF NOT EXISTS vector;                                 -- pgvector
CREATE INDEX ON documents USING hnsw (embedding vector_cosine_ops);    -- for approximate search
CREATE INDEX ON documents (lang);                                      -- for filtering
SELECT id FROM documents WHERE lang = 'ja' ORDER BY embedding <=> $1 LIMIT 10;
```

The optimizer decides which index to use. `EXPLAIN (ANALYZE, BUFFERS)` shows what it chose and how many pages came from the buffer pool.

### Same Type, Different Design

Choosing a type doesn't end the decisions.

- **Composite index**: built on several columns, such as (member_id, loaned_at). A B-tree works best when the leading column has a condition.
- **Covering index**: adds columns with `INCLUDE` so a query can be answered without touching the table (an index-only scan). The index grows, and the benefit fades on frequently updated tables.
- **Partial index**: built only on rows that match a condition.
- **No index**: for small tables or queries that read most rows, the optimizer picks a sequential scan anyway.

A partial index limits what gets organized, keeping Update and Memory down. A library may only ever check loans that haven't been returned yet.

```sql
CREATE INDEX ON loans (due_date) WHERE returned_at IS NULL;  -- only open loans
```

However many millions of returned loans pile up, only the open ones go into the index. The catch is that it's only used when the query's condition includes `returned_at IS NULL`.

## Designing Access to Knowledge

Back to the library. The same collection needed different organization depending on whether you wanted one ISBN, a range of years, a keyword, or books with similar content. I find it useful to split this into four layers.

![Four layers from top to bottom, information need, knowledge representation, retrieval model, and access method, with the example of finding similar books](/images/writings/the-art-of-finding-information/en/layers.svg)

*Figure 12: Four layers of information access. A framing for this article, not a standard taxonomy*

You have an **information need**, books like this one. You choose a **knowledge representation**, embeddings. You choose a **retrieval model**, k-NN by cosine similarity. Only then do you choose an **access method**, HNSW. The index isn't the starting point; it's the last choice in that chain.

The representation layer has its own options. Controlled vocabularies and thesauri in libraries link variant terms and related subjects. Ontologies describe concepts, relations, and constraints formally. Embeddings map information into a vector space by learning and handle similarity as distance. These can complement each other, but they are not the same thing, and none of them is a database index by itself. Hybrid search and RAG, which combine keyword search, structured filters, vector search, and knowledge graphs, are partly a question of how to combine these layers. That's something I'd like to think about next.

Storing information and making it findable are different problems. Designing an index means asking what you want to find, then keeping the information that search needs, in a structure that fits it, ahead of time. Just as there's no single right way to organize information, there's no index that is best in every situation.

### References

- CMU, [15-445/645 Intro to Database Systems, Fall 2025](https://15445.courses.cs.cmu.edu/fall2025/schedule.html). Lecture #07 [Hash Tables](https://15445.courses.cs.cmu.edu/fall2025/slides/07-hashtables.pdf), #08 [Indexes & Filters I](https://15445.courses.cs.cmu.edu/fall2025/slides/08-indexes1.pdf), #09 [Indexes & Filters II](https://15445.courses.cs.cmu.edu/fall2025/slides/09-indexes2.pdf).
- Pat Riva, Patrick Le Bœuf, Maja Žumer. [IFLA Library Reference Model: A Conceptual Model for Bibliographic Information](https://repository.ifla.org/handle/20.500.14598/40). IFLA, 2017 (as amended through December 2017).
- National Diet Library, Japan. [Web NDL Authorities](https://id.ndl.go.jp/auth/ndla/).
- W3C, [SKOS Simple Knowledge Organization System Primer](https://www.w3.org/TR/skos-primer/), 2009. [OWL 2 Web Ontology Language Document Overview](https://www.w3.org/TR/owl-overview/).
- Christopher D. Manning, Prabhakar Raghavan, Hinrich Schütze. [Introduction to Information Retrieval](https://nlp.stanford.edu/IR-book/). Cambridge University Press, 2008.
- Manos Athanassoulis, Michael S. Kester, Lukas M. Maas, Radu Stoica, Stratos Idreos, Anastasia Ailamaki, Mark Callaghan. "[Designing Access Methods: The RUM Conjecture](https://openproceedings.org/2016/conf/edbt/paper-12.pdf)." EDBT, 2016.
- William Pugh. "Skip Lists: A Probabilistic Alternative to Balanced Trees." Communications of the ACM, 33(6), 1990.
- Viktor Leis, Alfons Kemper, Thomas Neumann. "The Adaptive Radix Tree: ARTful Indexing for Main-Memory Databases." ICDE, 2013.
- Yu. A. Malkov, D. A. Yashunin. "[Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs](https://arxiv.org/abs/1603.09320)." IEEE TPAMI, 2020.
- PostgreSQL 17, [Index Types](https://www.postgresql.org/docs/17/indexes-types.html), [Multicolumn Indexes](https://www.postgresql.org/docs/17/indexes-multicolumn.html), [Partial Indexes](https://www.postgresql.org/docs/17/indexes-partial.html), [Index-Only Scans and Covering Indexes](https://www.postgresql.org/docs/17/indexes-index-only-scans.html), [Operator Classes and Operator Families](https://www.postgresql.org/docs/17/indexes-opclass.html), [Preferred Index Types for Text Search](https://www.postgresql.org/docs/17/textsearch-indexes.html), [Hash Indexes](https://www.postgresql.org/docs/17/hash-index.html), [BRIN Indexes](https://www.postgresql.org/docs/17/brin.html), [GIN Indexes](https://www.postgresql.org/docs/17/gin.html).
- MySQL 8.4, [Clustered and Secondary Indexes](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html), [Adaptive Hash Index](https://dev.mysql.com/doc/refman/8.4/en/innodb-adaptive-hash.html), [CREATE INDEX](https://dev.mysql.com/doc/refman/8.4/en/create-index.html), [innodb_adaptive_hash_index](https://dev.mysql.com/doc/refman/8.4/en/innodb-parameters.html#sysvar_innodb_adaptive_hash_index).
- RocksDB Wiki, [MemTable](https://github.com/facebook/rocksdb/wiki/MemTable).
- [pgvector](https://github.com/pgvector/pgvector).
- Qdrant, [Indexing](https://qdrant.tech/documentation/concepts/indexing/).

All figures are schematics generated by the [script in this repository](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/the-art-of-finding-information).
