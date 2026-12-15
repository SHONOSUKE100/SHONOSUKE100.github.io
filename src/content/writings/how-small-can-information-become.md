---
title: "How Small Can Information Become? From Shannon to Language Models"
locale: en
description: "Two pieces of data of the same length can differ in how much they compress. Starting from coin flips and a four-letter code, I look at why entropy is the limit of lossless compression, then follow Shannon's prediction experiment on English, cross-entropy, and arithmetic coding to the way language models are trained."
publishedAt: 2026-12-15
category: "learning-data"
tags: ["information-theory", "compression", "machine-learning"]
draft: true
---

## How Small Can Information Become?

Here are two bit strings, each 32 bits long.

```text
A: 01010101010101010101010101010101
B: 10110010001101011001110010100110
```

For A, it's enough to say "01, sixteen times." You don't have to list 32 digits; the original string can be rebuilt exactly from that short description. For B, no comparably short rule is easy to find.

![The 32-bit strings A and B. A can be rewritten as "01 × 16," but B has no short rule that is easy to spot](/images/writings/how-small-can-information-become/en/regularity.svg)

*Figure 1: Same 32 bits, but only one is easy to rewrite shorter*

Why can two pieces of data with the same length be compressed by different amounts?

Compression here doesn't mean throwing part of the data away. It means finding regularity or repetition in the data and expressing the same content more briefly. This article considers only **lossless compression**, where the shorter form can be turned back into the original without a single bit changing. Lossy compression, which tolerates some degradation and is common for images and audio, is out of scope.

I'm not claiming that B can't be made any shorter. I just can't see a rule right away, and a cleverer view might find one. Declaring that a single string can't be compressed further turns out to be quite hard. So information theory looks not at individual strings but at the **process** that produces them.

This article starts from 3Blue1Brown's (Grant Sanderson's) three-part video series "Compression & Intelligence," and works through the question while going back to Shannon's original papers.

## Measuring Information

In 1948, Claude Shannon at Bell Labs published "A Mathematical Theory of Communication." How efficiently and how reliably can a message be sent over a channel like a telephone line or a telegraph? To treat that question mathematically, Shannon first defined an amount of information.

What matters here is that this amount has nothing to do with the meaning or importance of a message. Shannon says at the start of the paper that the semantic aspects of communication are irrelevant to the engineering problem. What gets measured is how unpredictable the outcome was for the receiver.

Consider three coins:

- A fair coin that lands heads or tails 50% of the time each
- A biased coin that lands heads 90% of the time and tails 10%
- A coin that always lands heads

If you know the coin always lands heads, there's no need to report the result; you know the answer before asking. With a fair coin, you can't tell which side came up until you're told. The biased coin is in between: hearing "heads" is hardly surprising, but hearing "tails" is.

So we take the view that the less likely an event is, the more information you get when you learn it happened. The **self-information** of an event $x$ with probability $P(x)$ is defined as

$$
I(x) = -\log_2 P(x)
$$

If the probability is 1, then $\log_2 1 = 0$, so the information is 0. As the probability shrinks, the value grows.

![A plot of self-information −log₂ p. It is 0 at p = 1, 0.15 for heads on a 90% coin, 1 for a fair coin, 2 at probability 1/4, and 3.32 for tails on a 90% coin](/images/writings/how-small-can-information-become/en/self-information.svg)

*Figure 2: Probability and self-information. The smaller the probability, the faster it grows*

Why a logarithm? One reason is how it behaves when independent events are combined. The probability of flipping a fair coin twice and getting heads then tails is $\frac12 \times \frac12 = \frac14$: probabilities multiply. But the information from learning both results should be the information from the first flip plus that from the second. A logarithm turns multiplication into addition, which is exactly what we need.

$$
-\log_2(pq) = -\log_2 p - \log_2 q
$$

With base 2, the unit is the **bit**. One flip of a fair coin carries $-\log_2 \frac12 = 1$ bit, matching what a single 0 or 1 can convey. Shannon's paper calls this unit the bit and credits the word to J. W. Tukey. For the biased coin, heads carries $-\log_2 0.9 \approx 0.15$ bits and tails $-\log_2 0.1 \approx 3.32$ bits.

## What Entropy Is

Self-information is about a single outcome. Flip the biased coin many times and you get mostly 0.15-bit heads with an occasional 3.32-bit tails. So how much information comes out per flip, on average?

That's what **entropy** measures. It's defined as the expected value of self-information, the average weighted by probability.

$$
H(X) = -\sum_x P(x) \log_2 P(x)
$$

Reading the formula piece by piece, $-\log_2 P(x)$ is the information when outcome $x$ occurs, and $P(x)$ is how often it occurs. Multiply them and add over all outcomes, and you get the average information per trial.

For the fair coin,

$$
H(X) = -0.5\log_2 0.5 - 0.5\log_2 0.5 = 1
$$

and for the coin that lands heads 90% of the time,

$$
H(X) = -0.9\log_2 0.9 - 0.1\log_2 0.1 \approx 0.469
$$

Varying the probability of heads gives the following.

| Probability of heads | Entropy |
| ---: | ---: |
| 50% | 1.000 bit |
| 75% | 0.811 bit |
| 90% | 0.469 bit |
| 99% | 0.081 bit |
| 100% | 0 bit |

![A plot of binary entropy H(p). It peaks at 1 when p = 0.5 and is 0 at p = 0 and 1](/images/writings/how-small-can-information-become/en/binary-entropy.svg)

*Figure 3: Probability of heads and entropy. It is largest at p = 0.5, where the outcome is hardest to predict*

Entropy is often described as a measure of uncertainty. Here, though, I want to pin down a more concrete meaning. The entropy of the 90% heads coin is 0.469 bits. A single flip has only two outcomes, heads or tails. What could it mean to represent one of them in 0.469 bits?

## Why Entropy Is the Limit of Compression

### Short Codes for Common Letters

Shannon's 1948 paper includes an example like this: a source that emits the letters A, B, C, and D independently, with these probabilities.

| Letter | Probability | Code |
| --- | ---: | --- |
| A | 50% | 0 |
| B | 25% | 10 |
| C | 12.5% | 110 |
| D | 12.5% | 111 |

To tell four letters apart, a fixed-length code with 2 bits per letter, such as 00, 01, 10, 11, is enough. But A makes up half of everything. If common letters get short codes and rare letters long ones, the average should drop. With the codes in the table, the average length per letter is

$$
L = 0.5 \times 1 + 0.25 \times 2 + 0.125 \times 3 + 0.125 \times 3 = 1.75
$$

bits. Compute this source's entropy and it is also 1.75 bits. The paper notes that this code achieves the entropy exactly.

![A comparison of four letters' probabilities with fixed-length and variable-length codes; the average lengths are 2 bits and 1.75 bits. On the right is the binary tree of the variable-length code](/images/writings/how-small-can-information-become/en/prefix-code.svg)

*Figure 4: Fixed-length and variable-length codes. The variable-length code places each letter at a leaf of a binary tree*

Sending codes of different lengths back to back looks as if it would make the boundaries ambiguous. But this code can be read uniquely without separators, because no codeword is the beginning of another. Starting with 0 means A, 10 means B, 110 means C; reading from the front settles every boundary. Such a code is called a **prefix code**. Seen as paths in a binary tree, as on the right of Figure 4, this corresponds to letters sitting only at the leaves.

This example worked so neatly because every probability is a power of $\frac12$. Each letter's code length equals its self-information $-\log_2 P(x)$: 1 bit for A, 2 for B, and 3 for C and D. When code lengths match self-information, the average length is exactly the entropy.

### When the Ideal Length Isn't a Whole Number

What about the 90% heads coin? Heads carries 0.15 bits and tails 3.32 bits, but you can't assign a 0.15-bit code to one flip. A code is a sequence of 0s and 1s, so its length must be a whole number. Coding one flip at a time, the best you can do is 1 bit, 0 for heads and 1 for tails, which is far from 0.469 bits.

So instead of one flip at a time, we encode several flips together as a single codeword. Then the length per flip is no longer tied to whole numbers. How far can we shrink it if we group many flips?

### Only a Few Sequences Actually Occur

Flip the 90% heads coin 1,000 times. There are $2^{1000}$ possible sequences of heads and tails. With no cleverness, telling them apart takes 1,000 bits.

But not all $2^{1000}$ sequences are equally likely. The number of heads will almost certainly be close to 900. In a simulation that repeated the 1,000 flips 10,000 times, the number of heads ranged from 857 to 934, and 99.88% of the runs fell between 870 and 930.

![For 1,000 flips of a 90% heads coin, the number and probability of sequences by number of heads. The number of sequences peaks at about 2^995 at 500 heads, but the probability is concentrated near 900, with 99.87% between 870 and 930](/images/writings/how-small-can-information-become/en/typical-set.svg)

*Figure 5: Number of sequences (top) and probability (bottom) by number of heads. The shaded band is 870 to 930 heads*

The top of Figure 5 shows how many sequences have each number of heads. The count is largest at 500, half heads and half tails, with about $2^{995}$ sequences. Yet as the bottom shows, nearly all the probability sits near 900. The probability of exactly 500 heads is effectively zero.

It's worth separating a fraction of the count from a fraction of the probability. There are about $2^{553}$ sequences with 870 to 930 heads, and they account for 99.87% of the probability. By count, though, they are only $2^{-447}$ of all $2^{1000}$ sequences. Many sequences are possible, but the ones that actually occur are a tiny slice of them.

There's another surprise. The single most likely sequence is 1,000 heads in a row, with probability $0.9^{1000} \approx 2^{-152}$. A sequence with exactly 900 heads is far less likely, $2^{-469}$ each. Even so, there are about $2^{464}$ sequences with 900 heads, so together they are much more likely than the all-heads case.

This is the intuition behind the **typical set**. When $n$ items are drawn independently from the same distribution and $n$ is large, nearly every sequence that actually appears has probability of roughly $2^{-nH(X)}$. The number of such typical sequences is, on an exponential scale, about

$$
2^{nH(X)}
$$

For 1,000 flips of the 90% heads coin, $nH(X) = 1000 \times 0.469 \approx 469$. The 870 to 930 band in Figure 5 is drawn with some slack, so it holds a few more sequences, $2^{553}$. As $n$ grows, the range holding most of the probability narrows relative to $n$, and the exponent per flip approaches $H(X)$. Theorems 3 and 4 of Shannon's paper state this.

If there are only about $2^{nH(X)}$ typical sequences, numbering them takes

$$
\log_2 2^{nH(X)} = nH(X)
$$

bits. For 1,000 flips, that's about 469 bits, or 0.469 bits per flip. This answers the earlier question of what it means to represent one coin flip in 0.469 bits. One flip at a time is impossible, but if you encode a long sequence as a whole, the average per flip can shrink down to the entropy.

### The Source Coding Theorem

All of this is summed up in the **source coding theorem**. When symbols drawn independently from the same distribution are encoded losslessly, the average length per symbol can't be made smaller than the entropy $H(X)$, however clever the code. And by encoding long enough sequences together, it can be brought as close to $H(X)$ as you like.

Why can't we go below it? The typical sequences alone number about $2^{nH(X)}$, and they hold nearly all the probability. A lossless code can't give two different sequences the same codeword. With codes clearly shorter than $nH(X)$ bits, there aren't enough codewords for the typical sequences, and many of them can't be told apart. Trying to push the average below $H(X)$ always breaks somewhere.

Why can we get close? Give each typical sequence a number of about $nH(X)$ bits, and use some separate, longer code for everything else. Atypical sequences are rare, so their long codes barely raise the average. Shannon's own proof works this way too: it splits sequences into a high-probability group and a low-probability group and gives the latter a separate code marked by start and stop signals.

For coding one symbol at a time, there's also a precise relationship. When the distribution is known and symbols are encoded one by one with a binary prefix code, the average length $L$ of an optimal code satisfies

$$
H(X) \leq L < H(X) + 1
$$

The left inequality is a lower bound that holds for any uniquely decodable code. The right one is achieved by setting each symbol's length to its self-information rounded up, $\lceil -\log_2 P(x) \rceil$. Treating $n$ symbols as one block, the block's entropy is $nH(X)$, so the average per symbol is at least $H(X)$ and less than $H(X) + \frac{1}{n}$. This formula, too, shows why grouping brings you closer to the limit.

Finally, the average and individual pieces of data shouldn't be confused. Entropy gives a lower bound on the average code length. It doesn't mean every sequence takes exactly $nH(X)$ bits. A lossless code must also represent atypical sequences in a decodable way, and those need codes much longer than $nH(X)$. In the simulation, the ideal code length $-\log_2 P(\text{sequence})$ under the true probabilities averaged 0.4686 bits per flip, but individual runs ranged from 0.361 to 0.605 bits. No lossless compressor can make every input shorter.

## Shannon Used People to Measure the Information in English

### Context Changes the Probabilities

In the coin example, every flip was independent. English text isn't like that. The probability of a letter depends heavily on the letters before it. Q is almost always followed by U, and TH is often followed by E. With longer context, words, grammar, and the flow of the text all help predict the next letter.

So we think of each letter's probability as conditioned on the letters before it.

$$
P(x_t \mid x_1, \ldots, x_{t-1})
$$

This is the probability that the $t$-th letter is $x_t$, given the first through $(t-1)$-th letters. Knowing the context makes the next letter more predictable, and the entropy per letter goes down. The entropy per letter when arbitrarily long context is taken into account is called the language's **entropy rate**.

In his 1951 paper "Prediction and Entropy of Printed English," Shannon set out to estimate this value. He first computed what could be computed from statistical tables, for a 26-letter alphabet ignoring spaces and punctuation.

| Statistics used | Information per letter |
| --- | ---: |
| Assume all 26 letters equally likely | 4.70 bits |
| Use letter frequencies | 4.14 bits |
| Use the relationship with the previous letter | 3.56 bits |
| Use the relationship with the previous two letters | 3.3 bits |
| Human prediction with long context (below) | about 1 bit |

The first four rows are computed for 26 letters without the space. The last row comes from the experiment described next and uses 27 symbols including the space, so the conditions don't match. Shannon also did the same calculations for 27 letters including the space, getting 4.76, 4.03, 3.32, and 3.1 bits. The value using two previous letters is a rough estimate with a correction, because the trigram table of the time didn't count letter triples that span word boundaries, and the paper calls it less reliable than the others.

Statistical tables could go only as far as two previous letters. Beyond that, there are too many combinations to tabulate. So Shannon turned to the best available store of English statistics: people who speak English.

### Counting the Rank of Each Guess

The experiment works like this:

1. Prepare a passage of English the subject hasn't seen.
2. Show the subject the text so far.
3. Ask them to guess the next letter.
4. If the guess is wrong, have them keep guessing until they get it.
5. Record which guess was correct.
6. Estimate upper and lower bounds on the entropy from the distribution of those guess numbers.

Try it yourself. What letter fills the blank?

```text
The sun rises in the eas_
```

Most people would guess t on the first try. I made up this sentence for illustration; it isn't from the paper. In one example in the paper, out of 102 symbols the subject guessed right on the first try 79 times, on the second 8 times, on the third 3 times, on the fourth and fifth twice each, and needed more than five guesses only 8 times. About another example, Shannon also notes that errors tend to come at the start of words, where the line of thought has more ways to branch.

![Top, the procedure of the prediction experiment. Bottom, a chart from Table I of Shannon 1951 of how often the first guess was right, by number of preceding letters known: 18.2 with none, 60 with 14, and 80 with about 100](/images/writings/how-small-can-information-become/en/shannon-prediction.svg)

*Figure 6: Shannon's prediction experiment. The chart plots row 1 of Table I in Shannon (1951)*

To see how context length matters, Shannon ran a more involved experiment. He picked 100 passages of 15 letters at random from a book and had the subject guess each one letter by letter from the start. That gave 100 guesses each with 0, 1, 2, …, 14 preceding letters visible. He also ran a similar test with about 100 preceding letters visible. The bottom of Figure 6 takes the number of first-guess successes from Table I, which summarizes these results. The 18.2 with nothing visible and the 29.2 with one letter visible weren't measured; they were calculated from letter and digram frequency tables. First-guess successes tend to rise as more letters are visible, and with about 100 letters visible, 80 of 100 first guesses were right. (Table I labels each column by the number of visible letters plus one, so that column is numbered 100.)

The clever part is that the subject was never asked for probabilities. Ask someone "what's the probability that the next letter is E?" and you won't get a meaningful answer. Shannon recorded only the rank: which guess was right.

Even so, the sequence of ranks carries the same information as the original text. Shannon explains it like this. Suppose the subject had an identical twin who would make exactly the same guesses. Hand the twin only the sequence of ranks, and they can rebuild the original text by following the same steps: "the first guess," "the third guess," and so on. In other words, the sequence of ranks is a lossless transformation of the text. And a predictor that uses context well produces more 1s, so the distribution of ranks becomes skewed. A skewed distribution has low entropy, so the degree of skew gives an estimate of the text's entropy.

The paper derives formulas for upper and lower bounds from the distribution of ranks and applies them to Table I. With about 100 preceding letters visible, the range for 27 symbols is 0.6 to 1.3 bits per letter. The paper's introduction summarizes that in ordinary literary English, long-range effects of up to 100 letters bring the entropy down to something on the order of one bit per letter.

Two caveats. First, this estimate rests on one subject and limited samples. The paper itself acknowledges that sampling error is still considerable and that the lower bound was proved for an ideal predictor, so applying it to human predictions involves assumptions. Second, this experiment was not an early version of today's language models. Shannon didn't build a predicting machine; he devised a way to study the statistical structure of a language using human prediction. Still, the idea that measuring how predictable something is tells you how compressible it is leads directly to the rest of this article.

## Cross-Entropy: What Happens When You Use the Wrong Probabilities

So far we've assumed we know the probabilities that generate the data. For the 90% heads coin, we could design codes around that 90%. In reality, though, the true distribution can't be known exactly. All we have is a distribution estimated from data.

Call the true distribution $P$ and the estimate $Q$.

- True distribution $P$: heads 90%, tails 10%
- Estimated distribution $Q$: heads 70%, tails 30%

If we trust $Q$ and build codes from it, heads gets a code of $-\log_2 0.7 \approx 0.51$ bits and tails $-\log_2 0.3 \approx 1.74$ bits (encoding long sequences together lets us approach these lengths). But heads actually comes up 90% of the time. The average length per flip is then

$$
H(P, Q) = -\sum_x P(x) \log_2 Q(x)
$$

This is the **cross-entropy**. Inside the logarithm is $Q$, used to design the code, and the weights are $P$, how often each outcome really occurs. Compared with the entropy formula, only the probability inside the logarithm has changed.

| Model's probability of heads | Cross-entropy |
| ---: | ---: |
| 90% | about 0.469 bit |
| 70% | about 0.637 bit |
| 50% | 1.000 bit |

The true distribution $P$ hasn't changed. Only the $Q$ used to build the code has. Yet the average length needed grows from 0.469 bits to 0.637 bits to 1 bit. In the simulation, encoding the same 10,000 runs with the three models gave ideal code lengths averaging 0.4686, 0.6367, and 1.0 bits per flip, matching this table closely.

![The cross-entropy curve with the true distribution fixed at heads 0.9 as the model's estimate q varies. The minimum, at q = 0.9, is 0.469, equal to the entropy. The gap between the curve and the entropy is the KL divergence](/images/writings/how-small-can-information-become/en/cross-entropy.svg)

*Figure 7: Cross-entropy with the true distribution fixed. The shaded area is the extra bits caused by a wrong estimate*

As Figure 7 shows, cross-entropy is smallest when $Q = P$, where it equals the entropy. For any other $Q$, it is always larger. The gap is the **KL divergence**.

$$
D_{\mathrm{KL}}(P \,\|\, Q) = \sum_x P(x) \log_2 \frac{P(x)}{Q(x)}
$$

The three quantities are related by

$$
H(P, Q) = H(P) + D_{\mathrm{KL}}(P \,\|\, Q)
$$

In the language of compression: the entropy $H(P)$ is the theoretical limit you could reach if you knew the true distribution. The KL divergence is the extra code length you pay for estimating the distribution wrongly. The cross-entropy is their sum, the average length you actually need when coding with your estimate. When $Q$ says heads is 70%, the extra is about 0.168 bits; at 50%, about 0.531 bits.

Seen this way, it becomes clear why cross-entropy is used to evaluate predictive models. Whoever builds the model can't change the true distribution $P$ that generates the data, so $H(P)$ doesn't move. Improving the model can only shrink the KL divergence. Lowering cross-entropy means being able to encode the data more briefly, and at the same time bringing the model's distribution closer to the true one.

## From Probabilities to Actual Compression: Arithmetic Coding

Everything so far has been about ideal code lengths. Given a probability model, can we use it for actual compression? One answer is **arithmetic coding**.

Arithmetic coding doesn't give each letter a fixed bit string. Instead, it represents the whole string as a small interval between 0 and 1. As an example, suppose three letters occur with these probabilities:

- A: 50%
- B: 30%
- C: 20%

First, split the interval $[0, 1)$ in proportion to the probabilities: A gets $[0, 0.5)$, B gets $[0.5, 0.8)$, and C gets $[0.8, 1)$. To encode the string AB, choose A's interval $[0, 0.5)$ and split it again in the same proportions. Within it, B's part, $[0.25, 0.4)$, is the interval for AB.

![The interval [0, 1) is split into A, B, and C; splitting A's interval again gives AB's interval [0.25, 0.4). Splitting that again gives ABC = [0.37, 0.4)](/images/writings/how-small-can-information-become/en/arithmetic-coding.svg)

*Figure 8: Arithmetic coding. Each letter narrows the interval in proportion to its probability*

The longer the string, the narrower the interval. The interval's width is exactly the probability of the string. AB's interval has width $0.5 \times 0.3 = 0.15$, and ABC's is $0.5 \times 0.3 \times 0.2 = 0.03$. If each letter's probability depends on context, multiply the conditional probabilities in turn.

$$
P(x_1, \ldots, x_n) = \prod_{t=1}^{n} P(x_t \mid x_1, \ldots, x_{t-1})
$$

To point to a number inside an interval of width $w$, you need about $-\log_2 w$ binary digits. A wide interval takes few digits; a narrow one takes many. So likely strings are represented briefly and unlikely ones at length, and the whole string's code length comes to about $-\log_2 P(x_1, \ldots, x_n)$. Since no letter's code length has to be rounded to a whole number, even the 90% heads coin can be compressed close to 0.469 bits per flip.

Real implementations, of course, need ways to compute with finite precision, to handle the end of the string, and to share information such as the string's length with the decoder, so they don't hit the ideal length exactly. What matters here is this: any model that can give the probabilities of the next symbol at each step can be turned into a compressor by pairing it with arithmetic coding. If the decoder has the same model, it can follow the same splits of the interval and recover the original string. The model plays the role that the identical twin played in Shannon's experiment, rebuilding the text from the ranks.

## What Language Models Learn

Today's large language models (LLMs) split text into units called tokens and are trained to output a probability distribution over the next token given the tokens so far. Training adjusts the model's parameters $\theta$ to reduce the **negative log-likelihood** of the actual training text:

$$
\mathcal{L} = -\sum_{t=1}^{T} \log Q_\theta(x_t \mid x_{<t})
$$

$Q_\theta(x_t \mid x_{<t})$ is the probability the model, having seen the earlier tokens $x_{<t}$, gave to the token $x_t$ that actually came next. This formula has almost the same shape as the ones we've already seen. With base-2 logarithms, each term is the self-information $-\log_2 Q_\theta$, and the whole is the total ideal code length of encoding the text with that model. Divided by the number of tokens, it's the average code length per token, which is the cross-entropy between the data's empirical distribution and the model's distribution. Machine learning code usually uses the natural logarithm, in which case the unit is the nat rather than the bit; dividing by $\ln 2 \approx 0.693$ converts to bits.

So training a model to predict the next token more accurately points in the same direction as making it able to encode the data more briefly, once paired with a suitable coding scheme such as arithmetic coding. In the terms of the previous section, what training reduces is not the fixed entropy but the part corresponding to the KL divergence.

In 1948, Shannon showed that knowing the probabilities determines the limit of compression. In 1951, he used human prediction to measure how predictable, and therefore how compressible, English is. Today's language models learn from data the probabilities of the next symbol and measure how good they are by cross-entropy, which is to say by code length. Prediction and compression are the same quantity seen from two sides.

"Language Modeling Is Compression" (ICLR 2024) by Delétang and colleagues at Google DeepMind studies this connection head-on. They paired language models trained mostly on text with arithmetic coding and compressed not just text but image and audio data too. In the paper's Table 1, Chinchilla 70B compresses grayscale ImageNet patches to 48.0% of their original size and LibriSpeech audio to 21.0%, beating PNG at 58.5% and FLAC at 30.3%. (The abstract gives 43.4% and 16.4%; I've quoted the values in the table.) The conditions matter, though. The data was compressed in chunks of 2,048 bytes, and the size of the model itself wasn't counted. If the model's parameters are included in the compressed size, the rate for 1GB of data exceeds 14,000%, far larger than the original. I'd also add that this is about using a language model to compress data, which is a separate matter from making the model itself smaller.

Back to the two bit strings at the start. A could be written briefly because it had a pattern. Information theory captures such patterns as probabilities and gives the limit of how short things can be made on average as the entropy. And the more accurately you can predict those probabilities, the closer you can get to that limit. Rewriting data more briefly and predicting what comes next are, mathematically, two sides of the same problem.

### References

- Claude E. Shannon. "[A Mathematical Theory of Communication](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf)." Bell System Technical Journal, 27, 1948. The unit of information and why logarithms (introduction), Theorems 3 and 4 (typical sequences), Theorem 9 and its proof (fundamental theorem for a noiseless channel), the A, B, C, D example (Section 10).
- Claude E. Shannon. "[Prediction and Entropy of Printed English](https://www.princeton.edu/~wbialek/rome/refs/shannon_51.pdf)." Bell System Technical Journal, 30(1), 1951. Estimates from statistical tables (Section 2), the prediction experiment (Section 3, Table I), upper and lower bounds (Sections 5 and 6).
- Thomas M. Cover, Joy A. Thomas. Elements of Information Theory, 2nd ed. Wiley, 2006. Bounds on the average length of prefix codes (Chapter 5).
- Grégoire Delétang, Anian Ruoss, et al. "[Language Modeling Is Compression](https://arxiv.org/abs/2309.10668)." ICLR, 2024.
- 3Blue1Brown (Grant Sanderson), Compression & Intelligence. Part 1 [How to invent entropy](https://www.3blue1brown.com/lessons/entropy/) ([YouTube](https://www.youtube.com/watch?v=l6DKRf-fAAM)), Part 2 [Cross-entropy: Compression ratios as loss functions](https://www.3blue1brown.com/lessons/cross-entropy/) ([YouTube](https://www.youtube.com/watch?v=GlYgs6v2YfU)), Part 3 [This algorithm changed how I think about compression](https://www.3blue1brown.com/lessons/arithmetic-codes/) ([YouTube](https://www.youtube.com/watch?v=qbsb9DpdZ6s)).

The figures and simulation were made with the [scripts in this repository](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/how-small-can-information-become). The values in Figure 6 are transcribed from Table I of Shannon (1951).
