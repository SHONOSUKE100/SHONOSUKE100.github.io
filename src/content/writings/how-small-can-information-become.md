---
title: "How Small Can Information Become? From Shannon to Language Models"
locale: en
description: "Starting from a game of guessing the next letter, I ask how many bits of information a letter of English really carries. Following the link between predicting well and writing briefly, I trace how training a language model connects to one of Shannon's thought experiments, and ask whether predicting well can be called intelligence."
publishedAt: 2026-12-15
category: "learning-data"
tags: ["information-theory", "compression", "machine-learning"]
draft: false
coverId: "information-compression"
---

## A Game of Guessing the Next Letter

Try to guess the missing letter.

```text
The sun rises in the eas_
```

You probably said t on the first try. I made up that sentence, but in 1951 Claude Shannon ran this same game as an experiment. He showed a subject a passage of English from the beginning and had them guess the next letter. If the guess was wrong, they kept guessing until it was right, and he recorded which guess it took. In one example in the paper, 79 of 102 letters were guessed right on the first try.

Here's where it gets interesting. The recorded guess numbers look something like this:

```text
1 1 1 5 1 1 2 1 1 2 1 1 …
```

Shannon pointed out that this list of numbers alone is enough to rebuild the original text. Imagine the subject has an identical twin who would make exactly the same guesses. Give the twin the numbers, and they guess along, reading "1 means my first guess is right," "5 means my fifth guess is right," and write out the original text exactly. So this list of numbers carries the same information as the text. And yet it's almost all 1s.

![Animation. At the top, a subject guesses THERE IS NO REVERSE ON A MOTORCYCLE A one symbol at a time, and the number of the guess that was right appears. At the bottom, a twin receives only those numbers and rebuilds the same text symbol by symbol](/images/writings/how-small-can-information-become/en/guessing-game.svg)

*Figure 1: Shannon's twin. The numbers are an actual record from Shannon (1951): 24 of the 37 symbols were right on the first guess*

A list that's almost all 1s feels like it could be written much more briefly than the text. How briefly? Put another way, how many bits of information does a letter of English really carry?

To tell 26 letters apart, $\log_2 26 \approx 4.7$ bits are enough. Shannon's experiment came out at about 1 bit. Where did the other 3.7 bits go?

Chasing that question, I want to follow one thread through this article. If you can predict well, you can write briefly. Prediction and compression are the same thing seen from two sides. And beyond that lies another question: does predicting well mean understanding something?

Let's start with a way to measure information.

## Counting Surprise

In 1948, Shannon, then at Bell Labs, defined an amount of information in "A Mathematical Theory of Communication." What it measures isn't meaning or importance. It's how unpredictable the outcome was for whoever receives it.

Take a coin that lands heads 90% of the time and tails 10%. Hearing "heads" is no surprise; hearing "tails" is. With a coin that always lands heads, there's no point in hearing the result at all. So the information from learning that something with probability $P(x)$ happened is defined as

$$
I(x) = -\log_2 P(x)
$$

It's 0 when the probability is 1 and grows as events get rarer. The logarithm is there because the probabilities of independent events multiply, while the information we get should add up. With base 2, the unit is the bit, and one flip of a fair coin carries exactly 1 bit. For the biased coin, heads carries about 0.15 bits and tails about 3.32 bits.

Average the surprise of each outcome, weighted by how often it occurs, and you get the **entropy**.

$$
H(X) = -\sum_x P(x) \log_2 P(x)
$$

It's 1 bit for a fair coin, 0 bits for a coin that always lands heads, and for the 90% heads coin,

$$
H(X) = -0.9\log_2 0.9 - 0.1\log_2 0.1 \approx 0.469
$$

bits.

Something doesn't add up, though. One flip has two outcomes, heads or tails, and encoding it takes at least one 0 or 1, a full bit. What could 0.469 bits mean?

## The Most Likely Outcome Almost Never Happens

The answer appears when you look at many flips together instead of one at a time.

Flip the 90% heads coin 1,000 times. There are $2^{1000}$ possible sequences of heads and tails. Which single sequence is most likely? Heads is more likely on every flip, so it's 1,000 heads in a row. Its probability, $0.9^{1000} \approx 2^{-152}$, is higher than that of any other sequence.

Yet you'll essentially never see all heads. In a simulation that repeated the 1,000 flips 10,000 times, the number of heads ranged from 857 to 934. Not only did all heads never happen, no run went past 950.

The reason is counting. A sequence with exactly 900 heads has probability $2^{-469}$, far less likely than all heads. But there are about $2^{464}$ such sequences. Each one is unlikely; together, they're overwhelmingly likely.

![For 1,000 flips of a 90% heads coin, the number and probability of sequences by number of heads. The number of sequences peaks at about 2^995 at 500 heads, but the probability is concentrated near 900, with 99.87% between 870 and 930](/images/writings/how-small-can-information-become/en/typical-set.svg)

*Figure 2: Number of sequences (top) and probability (bottom) by number of heads. The shaded band is 870 to 930 heads*

The top of Figure 2 shows that the number of sequences is largest at 500 heads, half and half, with about $2^{995}$ of them. But as the bottom shows, nearly all the probability sits near 900. The range from 870 to 930 alone holds 99.87% of the probability, yet it contains only about $2^{553}$ sequences, a mere $2^{-447}$ of all $2^{1000}$.

There are countless possible sequences, but the ones that actually turn up are a tiny slice of them. As the number of flips $n$ grows, the sequences that actually appear are almost all ones whose probability is roughly $2^{-nH(X)}$, and there are roughly $2^{nH(X)}$ of them. This is called the **typical set**. (The band in Figure 2 is drawn a bit wide, so it holds $2^{553}$ rather than $2^{469}$.)

Now 0.469 bits makes sense. If only about $2^{469}$ sequences actually occur, numbering them lets you tell 1,000 flips apart in about 469 bits, or 0.469 bits per flip. For the rare sequences, keep a separate, longer numbering; since they almost never occur, the average barely moves.

Going the other way, you can't make the average any shorter. Lossless compression can't give two sequences the same number, so distinguishing the roughly $2^{nH(X)}$ sequences that hold nearly all the probability takes about $nH(X)$ bits no matter what. This is the **source coding theorem**: entropy is the limit on how short things can be made on average. Shannon's own proof takes this shape too, splitting sequences into a likely group and the rest and giving the rest a separate code marked by start and stop signals.

But this is about averages. Individual pieces of data don't always get shorter. In the simulation, the ideal code length under the true probabilities averaged 0.4686 bits per flip, while individual runs ranged from 0.361 to 0.605 bits. No lossless compressor can make every input shorter.

## English Runs at About One Bit per Letter

Back to Shannon's experiment. In English, how likely a letter is depends on the letters before it. Q is almost always followed by U, and TH is often followed by E. So we need the probability given the letters so far:

$$
P(x_t \mid x_1, \ldots, x_{t-1})
$$

The more context you use, the more predictable the next letter becomes, and the lower the entropy per letter.

Shannon first computed what statistical tables allowed. For 26 letters without the space, assuming all letters equally likely gives 4.70 bits; using letter frequencies, 4.14 bits; using the previous letter, 3.56 bits; using the previous two, 3.3 bits. Longer contexts have too many combinations to tabulate.

So Shannon turned to the best store of English statistics there is: people. Ask someone "what's the probability that the next letter is E?" and you won't get a meaningful answer. But you can record which guess was right. As we saw at the start, that list of guess numbers carries the same information as the text. The better the predictions, the more 1s, and the more skewed the list. A skewed distribution has low entropy. So the distribution of guess numbers yields upper and lower bounds on the entropy of English.

![Top, the procedure of the prediction experiment. Bottom, a chart from Table I of Shannon 1951 of how often the first guess was right, by number of preceding letters known: 18.2 with none, 60 with 14, and 80 with about 100](/images/writings/how-small-can-information-become/en/shannon-prediction.svg)

*Figure 3: Shannon's prediction experiment. The chart plots row 1 of Table I in Shannon (1951)*

Shannon played the same game with 100 passages of 15 letters from a book, varying how many letters were visible, and also tried it with about 100 letters visible. As Figure 3 shows, the more letters visible, the more first guesses were right; with about 100 letters visible, 80 of 100 first guesses hit. The entropy estimated from this was 0.6 to 1.3 bits per letter, for 27 symbols including the space.

Of the 4.7 bits, about 3.7 were already predictable from the regularities of English: spelling, grammar, and the flow of the text. English text carries only about a quarter of the information it appears to.

Of course, this was a limited experiment with one subject, and Shannon himself acknowledged that sampling error was still considerable. Even so, the idea that measuring how predictable something is tells you how compressible it is, is a striking one. And that idea carries straight over into machine learning some seventy years later.

## The Price of a Wrong Guess

So far we've assumed we know the true probabilities. In reality, all we have are estimates. What happens when they're off?

Suppose a coin really lands heads 90% of the time, but you believe it's 70% and build your code accordingly. Call your belief $Q$ and the truth $P$. The average code length per flip is then

$$
H(P, Q) = -\sum_x P(x) \log_2 Q(x)
$$

The code lengths come from your belief $Q$; how often each outcome actually shows up comes from reality $P$. This is the **cross-entropy**. With a belief of 70%, it's about 0.637 bits; with 50%, 1 bit. Either way, it's longer than the 0.469 bits you'd get by correctly believing 90%. Encoding the same 10,000 simulated runs under those three beliefs gave averages of 0.4686, 0.6367, and 1.0 bits per flip.

![The cross-entropy curve with the true distribution fixed at heads 0.9 as the model's estimate q varies. The minimum, at q = 0.9, is 0.469, equal to the entropy. The gap between the curve and the entropy is the KL divergence](/images/writings/how-small-can-information-become/en/cross-entropy.svg)

*Figure 4: Cross-entropy with the true distribution fixed. The blue dot moves the estimate q, and the blue bar is the extra bits paid for a wrong belief (the KL divergence)*

The gap between the limit set by the true probabilities and what you actually pay is called the **KL divergence**.

$$
H(P, Q) = H(P) + D_{\mathrm{KL}}(P \,\|\, Q)
$$

The entropy $H(P)$ is a property of the data itself; no one can move it. Better predictions can only shrink the KL divergence. A model with low cross-entropy is one that can write the data briefly, and also one that predicts reality well.

In terms of Shannon's twin: a twin who guesses badly produces a list with fewer 1s, and so a longer one. A wrong guess is paid for in bits.

## Building the Twin from a Machine

Shannon's twin was a thought experiment. But anything that can give the probabilities of the next symbol can serve as the twin, and **arithmetic coding** turns that into real compression.

Arithmetic coding represents a whole string as a small interval between 0 and 1. Say A, B, and C occur 50%, 30%, and 20% of the time. Split $[0, 1)$ into three parts in those proportions; on reading A, move into A's part and split it again in the same proportions. Each letter read narrows the interval.

![The interval [0, 1) is split into A, B, and C; splitting A's interval again gives AB's interval [0.25, 0.4). Splitting that again gives ABC = [0.37, 0.4)](/images/writings/how-small-can-information-become/en/arithmetic-coding.svg)

*Figure 5: Arithmetic coding. Each letter splits the interval in proportion to the probabilities, and the chosen part is zoomed in. The strip at the top shows where the current interval sits in [0, 1)*

The width of the final interval is exactly the probability of the string: $0.5 \times 0.3 = 0.15$ for AB. Pointing to one spot in an interval of width $w$ takes about $-\log_2 w$ bits, so likely strings come out short and unlikely ones long. Since no letter's code has to be rounded to a whole number of bits, even the 90% heads coin can be squeezed close to 0.469 bits per flip. Real implementations come out slightly longer than ideal, because of finite precision and handling the end of the string.

If the decoder has the same probability model, it can split the intervals the same way and pull out the original string. That's Shannon's twin exactly. A good predictor makes a good compressor.

Today's large language models build exactly this kind of predictor. From the tokens so far (the units text is split into), they give a probability $Q_\theta$ for the next token, and they're trained to reduce this quantity over real training text:

$$
\mathcal{L} = -\sum_{t=1}^{T} \log Q_\theta(x_t \mid x_{<t})
$$

With base-2 logarithms, this is the ideal length of the text arithmetic-coded with this model, a number of bits. (Machine learning usually uses the natural logarithm, whose unit is the nat; divide by $\ln 2$ to get bits.) Training a language model amounts to building Shannon's twin from data and grading it in bits.

"Language Modeling Is Compression" (ICLR 2024) by Delétang and colleagues at Google DeepMind tried this out. Pairing language models trained mostly on text with arithmetic coding, they compressed even image and audio data smaller than PNG and FLAC. In the paper's Table 1, Chinchilla 70B shrinks ImageNet patches to 48.0% and LibriSpeech audio to 21.0% (the abstract says 43.4% and 16.4%). But those figures don't count the size of the model. Include its tens of billions of parameters in the compressed size, and 1GB of data comes out more than 140 times larger than it started. A good predictor makes a good compressor, but the predictor itself is enormous.

## Does Predicting Well Mean Understanding?

So far, one line runs from prediction to compression: the better you predict, the more briefly you can write the data. So what does it take to predict well?

It takes grasping the regularities in the data. And those regularities come in depths.

![Animation. Example sentences appear in order for spelling, grammar, knowledge, reasoning, and the story, and each blank fills in. Lower examples need deeper regularities to guess](/images/writings/how-small-can-information-become/en/prediction-ladder.svg)

*Figure 6: What it takes to guess what comes next. The examples were made up for illustration*

The top example in Figure 6 takes only spelling. Further down you need grammar, knowledge of the world, and simple reasoning. To guess what follows "the culprit is" at the end of a mystery novel, you have to have read the story and followed the plot.

To keep lowering its loss, a language model can't stop at shallow regularities. Once spelling and grammar are learned, all that's left is to capture deeper ones: knowledge, reasoning, context. That's why a model that compresses text well behaves as if it understands something, and it's why some people see intelligence at the end of the road from prediction to compression. The name of 3Blue1Brown's series, "Compression & Intelligence," points at the same question.

Still, a few things get in the way of saying flatly that a better compressor is more intelligent.

- **What counts toward the length.** As we saw in the previous section, if you count the model itself, a language model is a very inefficient compressor. How you count changes the verdict.
- **The loss has a floor.** Nothing goes below the entropy, so the unpredictability built into the text can't be removed by any model, however smart. And the loss alone doesn't tell you which regularities a model has captured.
- **Predicting isn't acting.** Guessing the next symbol is a different ability from setting goals and acting on the world.

That prediction gives you compression is mathematics. Whether you can call it intelligence is, I think, still an open question. Even so, being able to measure in bits how little you're surprised gives us one concrete yardstick for thinking about understanding and intelligence.

Back to eas_. That t carried almost no surprise. Most of English is made of letters like that, which is exactly why it can be written so briefly. Predicting and writing briefly are the same quantity, seen from two sides. And the deeper you can predict, the more of the text you can write briefly.

### References

- Claude E. Shannon. "[A Mathematical Theory of Communication](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf)." Bell System Technical Journal, 27, 1948.
- Claude E. Shannon. "[Prediction and Entropy of Printed English](https://www.princeton.edu/~wbialek/rome/refs/shannon_51.pdf)." Bell System Technical Journal, 30(1), 1951. Estimates from statistical tables (Section 2), the prediction experiment and the twin argument (Section 3, Table I), upper and lower bounds (Sections 5 and 6).
- Grégoire Delétang, Anian Ruoss, et al. "[Language Modeling Is Compression](https://arxiv.org/abs/2309.10668)." ICLR, 2024.
- 3Blue1Brown (Grant Sanderson), Compression & Intelligence. Part 1 [How to invent entropy](https://www.3blue1brown.com/lessons/entropy/) ([YouTube](https://www.youtube.com/watch?v=l6DKRf-fAAM)), Part 2 [Cross-entropy: Compression ratios as loss functions](https://www.3blue1brown.com/lessons/cross-entropy/) ([YouTube](https://www.youtube.com/watch?v=GlYgs6v2YfU)), Part 3 [This algorithm changed how I think about compression](https://www.3blue1brown.com/lessons/arithmetic-codes/) ([YouTube](https://www.youtube.com/watch?v=qbsb9DpdZ6s)).

The figures and simulation were made with the [scripts in this repository](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/how-small-can-information-become). The values in Figures 1 and 3 are transcribed from Shannon (1951).
