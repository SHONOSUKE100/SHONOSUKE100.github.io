---
title: "The Art of Finding Information: From Libraries to Database Indexes"
locale: en
description: "How do we find what we need without examining everything? From library catalogs and book indexes to B+Trees, inverted indexes, and vector search, I look at how the properties of information shape the way we design access methods."
publishedAt: 2026-12-12
category: "engineering-systems"
tags: ["database", "indexing", "information-retrieval"]
draft: false
coverId: "tree-search"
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

The cost of a lookup depends on the key length k, not on how many keys there are: O(k). Memory use depends on the key distribution and how nodes are represented; the Adaptive Radix Tree (ART) switches node layouts by the number of children (Leis et al., 2013). B+Trees can handle prefixes too, because keys starting with "data" form one contiguous range in sorted order.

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

Every method in that table had a "main cost." Why can't we make search fast for free? Let's go back to the library.

A library with no catalog has to check every shelf each time someone looks for a book. In return, a new book just goes on a shelf, and there's no catalog to store. At the other extreme, a card for every book lets you pull a card and go straight to the one you want. But each new book means writing a card and filing it in the right place, and you need room for as many cards as there are books.

There's a middle way, too. Label each shelf with just a range, say "books from 2019 to 2021." A search then has to look through every shelf whose range overlaps the request, end to end. But a new book at most widens a range a little, and you only write one label per shelf.

![A table comparing three approaches, no catalog, a card per book, and a range label per shelf, by how much a search checks, the work per new book, and the space the catalog takes](/images/writings/the-art-of-finding-information/en/library-tradeoff.svg)

*Figure 9: Three ways to run a library, and what each costs. Bar lengths are rough comparisons*

Databases face the same choice. The three approaches correspond to a full scan, a per-row index such as a B+Tree, and a summary per range of pages, usually called a zone map. Let's give the three costs names.

- **Read**: how much you read beyond the data you actually want
- **Update**: how much you rewrite to keep things organized when one item changes
- **Memory**: how much organizing information you keep on top of the data itself

In Figure 9, every approach pays somewhere. Athanassoulis and colleagues generalized this in "Designing Access Methods: The RUM Conjecture" (2016). Their conjecture is that bounding two of the three sets a lower bound on the third. As the name says, it's a conjecture, not a proven law, but it's a useful frame for thinking about design trade-offs.

The methods from the previous section read naturally in these terms. Hash gives up order to make exact-match reads small. A B+Tree pays Update, in splits and merges, to keep its order. An inverted index rewrites many posting lists whenever one document changes. HNSW spends Memory on the edges of its graph.

### A Fourth Axis: Accuracy

Searching for similar things adds one more axis. To find books like the one in your hand, you could look only at the shelf for its subject class. That's fast, but it misses books with close content that were classified elsewhere, just as IVF missed the point in a neighboring cell in Figure 8. Approximate nearest-neighbor search accepts a few misses like these in exchange for less Read.

So I'll treat how little you miss as a fourth axis, **Accuracy**. It isn't part of the original paper; I'm adding it here. A common measure is Recall@k, which, ignoring ties, can be written as:

![Recall@k is the number of items in both the exact top k and the approximate top k, divided by k. With k = 5 the lists share four items, so Recall@5 = 4 / 5 = 0.8](/images/writings/the-art-of-finding-information/en/recall-at-k.svg)

*Figure 10: Recall@k, defined and worked out. Differences in rank order don't count*

This is not the recall of information retrieval. ANN recall measures how close you got to the exact distance ranking. IR recall measures how many of the truly relevant documents you found. An index can return the exact nearest neighbors and still give results that don't help a person. The quality of the embedding and the search performance of the index are problems at different layers.

## Choosing an Index

Let me turn all this into a way of choosing an index. I think it works best in two stages.

![Stage one narrows candidates by query type; stage two decides by RUM, accuracy, data, and workload, including the option of no index](/images/writings/the-art-of-finding-information/en/index-selection.svg)

*Figure 11: Choosing an index in two stages. A framing for this article*

**Stage one narrows the candidates by what the query needs.** Exact match points to hash or a B+Tree; ranges and ordering to a B+Tree or a range summary; prefixes to a B+Tree or a radix tree; keywords and containment to an inverted index; similarity to HNSW, IVF, or exact search. If you need ranges, hash is out, however cheap it looks. A method has to answer the query before its costs are worth comparing.

**Stage two compares what's left on Read, Update, Memory, and, for approximate search, Accuracy.** How much each axis matters depends on the data (size, distribution, physical order) and the workload (how often you read and write, and how selective the queries are, meaning what fraction of rows match). RUM gives you the axes; the workload gives you the answer. Here are four common situations.

### Case A: Hash for Exact Matches Only?

Consider looking up one member by ID. Hash's average O(1) looks better than a B+Tree's O(log n), but in practice the gap is smaller than the complexity suggests. A B+Tree reaches a leaf in a few levels, and the nodes near the root are used so often that they tend to stay in memory. The real difference comes from index size, how much of it fits in memory, and the cost of handling collisions, and you only know it by measuring on your own data.

A B+Tree also handles ranges and sorting, so it copes when requirements grow. Hash is worth comparing when you know you'll only ever need equality. An implementation that stores a fixed-size hash value instead of the key can keep the index small for long keys like URLs or UUIDs.

**Rule of thumb:** start with a B+Tree. Compare hash when you're sure you only need equality, the keys are long, and memory is tight.

### Case B: A Per-Row Index or a Range Summary?

Consider a large table that keeps growing in time order, like loan history or access logs, queried by date range.

![Searching 12 pages of loan records for 3/6 to 3/7. A per-row index points to just two pages; a range summary uses a min and max per four pages, reads four pages, and rechecks them. Without correlation, every page is read](/images/writings/the-art-of-finding-information/en/row-index-vs-summary.svg)

*Figure 12: What a per-row index and a range summary keep. Page counts and ranges are illustrative*

A B+Tree keeps a key and a row location for every row, so it points straight at matching rows. A range summary keeps only the minimum and maximum for each range of consecutive pages. That makes it tiny, and appends barely touch it. In exchange, it reads every page in each range that overlaps the query and rechecks the rows one by one. Like the shelf labels in Figure 9, it gives up a little Read to save a lot of Memory.

The deal only works when values line up with physical order. If a library's books weren't shelved by year, every shelf's range would be wide, like "1990 to 2025," and you'd end up checking every shelf.

**Rule of thumb:** for a large, append-ordered history read in broad date ranges, use a range summary. For pinpoint lookups of a few rows, or when order and values are unrelated, use a B+Tree.

### Case C: An Inverted Index or No Index?

Consider searching for words in book descriptions, or for attribute containment. If you search often, an inverted index reads far less than checking every row. You pay on updates instead: adding one document means rewriting the posting list of every term in it.

So many implementations first collect new entries somewhere else and merge them into the main structure later in batches. Updates get faster, but every search also has to look at what's been collected, so searches slow down as it grows. The update cost is the same either way; the choice is whether to pay it now or later in bulk.

**Rule of thumb:** search often, use an inverted index. If you want consistent response times, hold back on batched merging. If you rarely search and update constantly, not creating an index at all is a legitimate choice.

### Case D: HNSW, IVF, or Exact Search?

Consider searching a large document collection for RAG. RAG itself isn't an index; it's a way of having an LLM answer using external information that was retrieved. What we're choosing here is the retrieval part.

By walking a graph, HNSW tends to reach high recall with few distance computations. In exchange, its edges take memory, and it adds edges on every insert, so builds are slow. IVF only keeps a list per cell, so it builds faster and uses less memory. But its recall depends on how many cells you scan, and the cells reflect the data distribution at the time they were built. These are general tendencies; which one is better for you is something to measure, recall and speed, on your own data.

With a small collection, exact search without an index may be enough. The same goes when attributes cut the candidates sharply. If a language filter leaves a few thousand documents, narrowing with a B+Tree on that column and computing exact distances avoids approximation misses entirely.

**Rule of thumb:** for large data where you want both speed and recall, HNSW; if build time or memory comes first, IVF; if the data is small or attributes narrow it enough, exact search.

### Same Type, Different Design

Choosing a type doesn't end the decisions.

- **Composite index**: built on several columns, such as (member ID, loan date). A B+Tree works best when the leading column has a condition. It's like an author catalog sorted by title within each author: you can't look up by title alone.
- **Covering index**: also stores the columns a query returns, so it can answer without touching the table. It's like writing the call number on each catalog card so the catalog alone is enough. The index grows, and so do updates.
- **Partial index**: built only on rows that match a condition. If a library only ever checks loans that haven't been returned, only those rows need to be indexed. However many millions of returned loans pile up, the index holds only the open ones, keeping Update and Memory down. The catch is that it's only usable when the query's condition includes "not returned."
- **No index**: for small tables or queries that read most rows, reading everything beats walking an index.

## In Real Databases

So far I've used the general names of these methods. Real DBMSs differ a little in names and constraints. Here's how the ones in this article map, within what I've covered.

**PostgreSQL 17**

- `btree`: the default, and the only type that can enforce uniqueness. To use it for `LIKE 'data%'` outside the C locale, you need an operator class such as `text_pattern_ops`.
- `hash`: stores only a 4-byte hash value instead of the key, so the documentation notes it can be much smaller than a B-tree for long keys. It covers a single column and can't check uniqueness.
- `brin`: a range summary. `pages_per_range` sets the range size, 128 pages by default.
- `gin`: an inverted index, used for full-text search and JSONB containment. Collecting new entries is `fastupdate`; the pending list moves into the main structure on VACUUM or autoanalyze, or when it exceeds `gin_pending_list_limit`.
- Composite indexes, covering indexes with `INCLUDE` (index-only scans), and partial indexes with `WHERE` are all available. `EXPLAIN (ANALYZE, BUFFERS)` shows which index was chosen and how many pages were read.

**pgvector**: an extension that adds `hnsw` and `ivfflat` to PostgreSQL. Its README describes HNSW as having a better speed-recall trade-off but slower builds and more memory, and IVFFlat as building faster with less memory but with a worse trade-off. HNSW's `ef_construction` (at build time) and `hnsw.ef_search` (at query time) set the size of the candidate list; larger values raise recall and cost speed. For IVFFlat, `ivfflat.probes` sets how many cells to scan. The README also suggests starting with an index on the filter column.

**MySQL 8.4 (InnoDB)**: each table is a B-tree on the primary key, the clustered index, much like a library shelving the books themselves in call-number order. Secondary indexes carry the primary key. In the `USING` clause of an ordinary index, HASH is available to engines like MEMORY, while InnoDB supports BTREE (FULLTEXT and SPATIAL are created as separate kinds of index). The adaptive hash index is something InnoDB builds internally on its own, and it is off by default in 8.4.

**Others**: a skip list is the default memtable in RocksDB. Radix trees such as ART are used mainly inside in-memory DBMSs. Among dedicated vector databases, Qdrant uses HNSW.

```sql
CREATE INDEX ON loans USING brin (loaned_at);                    -- range summary
CREATE INDEX ON loans (due_date) WHERE returned_at IS NULL;      -- only open loans
CREATE INDEX ON books USING gin (to_tsvector('english', description)) WITH (fastupdate = off);
CREATE INDEX ON documents USING hnsw (embedding vector_cosine_ops);  -- pgvector
```

## Designing Access to Knowledge

Back to the library. Many of the indexes in this article have a library tool that plays the same role.

| Library and information science | What is prepared in advance | In a database |
| --- | --- | --- |
| Cataloging | Descriptions that identify an item: title, author, ISBN | Which columns exist and what the keys are |
| Authority control | Access points with variant forms and namesakes reconciled | Key normalization (collation, term normalization) |
| Author and title catalogs | Access points in sorted order | B+Tree |
| Shelf arrangement | The order of the books themselves | The table's physical order, range summaries |
| Subject and back-of-book indexes | Mappings from terms to items | Inverted index |
| Classification | Divisions by subject | IVF cells (not a human-defined scheme) |
| References and related works | Links between items | HNSW graph (edges mean closeness) |

Laid side by side, the library turns out to live with the same trade-offs. More kinds of catalog mean more ways to search, and more cards to write for each new book, just as more indexes make writes heavier. A library can shelve its books in only one order, so if the shelves go by year, finding by author needs a catalog. A table likewise has only one physical order, and range summaries depend on it.

Authority control works before any index does. If "村上春樹" and "Murakami, Haruki" are recorded as different keys, even the fastest index finds only one of them. An index can only find what has become the same key. In databases, collations and term normalization in full-text search play this role.

Seen this way, several decisions come before choosing an index. I find it useful to split them into four layers.

![For four kinds of search, a table of the four layers, information need, representation, retrieval model, and access method, plus the library tool with the same role](/images/writings/the-art-of-finding-information/en/layers.svg)

*Figure 13: Four layers of information access, with library counterparts. A framing for this article, not a standard taxonomy*

Take the **information need** "books from 2020 to 2025." First, books are represented by a publication year attribute (**representation**); in a library, that's cataloging recording the year. Next, a book matches if its year falls in the range (**retrieval model**). Last, a B+Tree runs that quickly (**access method**). If the year was never recorded, no index can help. Finding similar books follows the same order: represent with embeddings, match by cosine k-NN, run with HNSW. The index isn't the starting point; it's the last choice in that chain.

In IFLA LRM terms, the three left columns of Figure 13 are close to Find, gathering resources by criteria, and the rightmost column is close to Explore, following relationships between resources. Hybrid search and RAG, which combine terms, attributes, and similarity, combine several columns of this table. That's something I'd like to think about next.

Storing information and making it findable are different problems. Designing an index means asking what you want to find, then keeping the information that search needs, in a structure that fits it, ahead of time. Libraries have spent centuries refining catalogs and indexes, and there is still no organization that is best in every situation.

### References

- CMU, [15-445/645 Intro to Database Systems, Fall 2025](https://15445.courses.cs.cmu.edu/fall2025/schedule.html). Lecture #07 [Hash Tables](https://15445.courses.cs.cmu.edu/fall2025/slides/07-hashtables.pdf), #08 [Indexes & Filters I](https://15445.courses.cs.cmu.edu/fall2025/slides/08-indexes1.pdf), #09 [Indexes & Filters II](https://15445.courses.cs.cmu.edu/fall2025/slides/09-indexes2.pdf).
- Pat Riva, Patrick Le Bœuf, Maja Žumer. [IFLA Library Reference Model: A Conceptual Model for Bibliographic Information](https://repository.ifla.org/handle/20.500.14598/40). IFLA, 2017 (as amended through December 2017).
- National Diet Library, Japan. [Web NDL Authorities](https://id.ndl.go.jp/auth/ndla/).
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
