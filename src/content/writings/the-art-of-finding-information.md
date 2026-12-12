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

The last column of that table is what Athanassoulis and colleagues generalized in "Designing Access Methods: The RUM Conjecture" (2016). They describe an access method's overheads along three axes: **Read** (extra data read to get what you need), **Update** (data physically rewritten per logical update), and **Memory** (auxiliary data stored on top of the base data). Their conjecture is that bounding two of these sets a lower bound on the third.

Keeping extra information to speed up reads means storing it and fixing it on every update. Still, as the name says, it's a conjecture, not a proven law. I find it most useful as a frame for thinking about design trade-offs.

Approximate search adds a fourth axis, **accuracy**, which is not part of the original paper; I'm adding it here. Ignoring ties, Recall@k can be written as:

```text
Recall@k = |exact top k ∩ approximate top k| / k
```

This is not the recall of information retrieval. ANN recall measures how close you got to the exact distance ranking. IR recall measures how many of the truly relevant documents you found. An index can return the exact nearest neighbors and still give results that don't help a person. The quality of the embedding and the search performance of the index are problems at different layers.

So when evaluating an index, look beyond complexity: the query conditions and their selectivity, how often you read versus update, the type and distribution of keys, CPU caches, memory, and storage I/O, and how much accuracy you need.

## Indexes in Practice

What a data structure can do and what a DBMS lets you choose are different things.

**PostgreSQL 17** offers six index types. B-tree is the default, handles equality, ranges, and sorting, and is the only type that can enforce uniqueness. Hash supports only `=`. GIN is an inverted index for values with multiple components, such as arrays, full-text documents, and JSONB. Beyond the seven structures above, BRIN keeps only a summary per range of blocks, which stays tiny for large tables whose values follow the physical order. GiST and SP-GiST are not single structures but frameworks that implement different search structures through operator classes; SP-GiST can express radix trees, quadtrees, and more.

**MySQL's InnoDB** stores each table as a B-tree on the primary key, the clustered index, with rows in the leaves. Secondary index records carry the primary key, which is used to find the row. That differs from PostgreSQL, where a B-tree entry points to a row in a separate heap. InnoDB's adaptive hash index is built automatically by InnoDB on frequently accessed B-tree pages; it is not a hash index you create, and InnoDB only offers BTREE as an index type.

**RocksDB** is an LSM-tree storage engine. Writes first go to an in-memory memtable, and its default implementation is a skip list. The skip list is one in-memory component, not RocksDB as a whole.

**pgvector** is a PostgreSQL extension. Without an index it does exact search; it can also build HNSW and IVFFlat indexes. Its README says HNSW has a better speed-recall trade-off but builds more slowly and uses more memory, while IVFFlat builds faster with less memory but has a worse trade-off and should be created after the table has data. Neither always wins, and for small data or when exact results matter, exact search is a real option. `hnsw.ef_search` and `ivfflat.probes` trade search breadth against accuracy. Qdrant, a dedicated vector database, also uses HNSW for its vector index. Faiss is a vector search library, not a DBMS.

| Search need | First choice | Watch for |
| --- | --- | --- |
| Exact ISBN match | B-tree / Hash | Do you also need ranges or uniqueness? |
| Publication date range | B-tree | Selectivity |
| Large append-only table in time order | BRIN | Correlation with physical order |
| Title prefix | B-tree (operator class) / radix-based | Collation |
| Keywords in the text | Inverted index / GIN | Tokenization, language config |
| Books with similar content | HNSW / IVFFlat | Recall, memory, build time |
| Ordered updates in memory | Skip list / ART | Locality, concurrency |
| Small table, or a query returning many rows | Scan | An index may not help |

Skip lists and ART mostly live inside database engines; PostgreSQL and MySQL users don't pick them directly. And even with an index in place, the optimizer may choose a sequential scan when a query reads most of the table.

Here are some candidate indexes for a `books` table in a hypothetical digital library. It assumes pgvector is installed and that the embedding dimension matches your model.

```sql
CREATE EXTENSION IF NOT EXISTS vector;  -- pgvector, once per database

CREATE TABLE books (
  id           bigint PRIMARY KEY,
  isbn         text NOT NULL,
  title        text NOT NULL,
  published_at date,
  description  text,
  embedding    vector(768)
);

-- Independent candidates, not a recommendation to create all of them
CREATE INDEX ON books (published_at);                                   -- ranges and sorting
CREATE INDEX ON books USING hash (isbn);                                -- if exact match is all you need
CREATE INDEX ON books (title text_pattern_ops);                         -- prefix match outside the C locale
CREATE INDEX ON books USING gin (to_tsvector('english', description));  -- English full-text search
CREATE INDEX ON books USING hnsw (embedding vector_cosine_ops);         -- similarity by cosine distance
```

The full-text index is used only when the query repeats the same expression and configuration, as in `to_tsvector('english', description) @@ to_tsquery('english', 'index & database')`. A similarity query looks like `ORDER BY embedding <=> $1 LIMIT 10`. `EXPLAIN (ANALYZE, BUFFERS)` shows which index was used and how many pages came from the buffer pool.

## Designing Access to Knowledge

Back to the library. The same collection needed different organization depending on whether you wanted one ISBN, a range of years, a keyword, or books with similar content. I find it useful to split this into four layers.

![Four layers from top to bottom, information need, knowledge representation, retrieval model, and access method, with the example of finding similar books](/images/writings/the-art-of-finding-information/en/layers.svg)

*Figure 9: Four layers of information access. A framing for this article, not a standard taxonomy*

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
- PostgreSQL 17, [Index Types](https://www.postgresql.org/docs/17/indexes-types.html), [Operator Classes and Operator Families](https://www.postgresql.org/docs/17/indexes-opclass.html), [Preferred Index Types for Text Search](https://www.postgresql.org/docs/17/textsearch-indexes.html).
- MySQL 8.4, [Clustered and Secondary Indexes](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html), [Adaptive Hash Index](https://dev.mysql.com/doc/refman/8.4/en/innodb-adaptive-hash.html), [CREATE INDEX](https://dev.mysql.com/doc/refman/8.4/en/create-index.html).
- RocksDB Wiki, [MemTable](https://github.com/facebook/rocksdb/wiki/MemTable).
- [pgvector](https://github.com/pgvector/pgvector).
- Qdrant, [Indexing](https://qdrant.tech/documentation/concepts/indexing/).

All figures are schematics generated by the [script in this repository](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/the-art-of-finding-information).
