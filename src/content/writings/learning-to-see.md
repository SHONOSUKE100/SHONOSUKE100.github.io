---
title: "Machines That Learn How to See the World: What Eight Small Experiments Reveal About Deep Learning"
locale: en
description: "What makes deep learning fascinating is not only that it gives answers, but that it learns how to represent the world in the first place. I check this by actually running eight experiments: bends, warped space, maps, words, physics, conversation, growth, and illusions."
publishedAt: 2026-12-04
category: "learning-data"
tags: ["machine-learning", "deep-learning", "visualization"]
draft: false
coverId: "learning-to-see"
---

## Introduction: Computers Were Machines That Handled Numbers

Computers handle images, sound, and words all as numbers. A photo is a list of brightness values per pixel; a sentence is a list of numbers per character.

But for a long time, people decided which numbers should stand for the world. To tell faces apart, measure the distance between the eyes; to sort documents, count how often each word appears. What computers did well was calculate on top of a representation that people had chosen.

Machine learning, and deep learning in particular, changed part of that. It can now learn from data not just how to calculate, but how to represent things in the first place.

In this article I want to check that with eight small experiments. Each runs on a Mac, and every figure and animation comes from a model that was actually trained. None are illustrations drawn for explanation.

| | Experiment | The question |
| --- | --- | --- |
| 1 | The world isn't a straight line | How does a model learn a curved relationship? |
| 2 | Folding the world | Can an unsolvable problem become solvable from another point of view? |
| 3 | Making a map without seeing one | Can the shape of a town be recovered from travel logs alone? |
| 4 | Words have shapes | Can meaning be expressed as lists of numbers? |
| 5 | Predicting the future revealed physics | Does predicting alone capture how things move? |
| 6 | AIs without language start talking | Does a system of symbols emerge when it's needed? |
| 7 | A picture grows from a single cell | Can a shape form with no one in charge? |
| 8 | Machines have illusions too | Do machines see what people see? |

Here is the conclusion up front.

> What makes deep learning fascinating isn't only that it can answer questions. It can build, from data, a way of re-representing the world so the answers become easy. And that representation is not necessarily the one people would use.

## Experiment 1: The World Isn't a Straight Line

### The Question

Most relationships in the world are not straight. Temperature and electricity use, dose and effect: they bend and wave. How does a computer learn curved relationships like these?

### What the Model Learned

I took the function `sin(2x) + 0.3·cos(5x)`, a big wave with a small wave on top, and sampled 200 points from it with a little noise. The models only ever see x between −3 and 2. The range from 2 to 4 is never shown.

Six models learned from these points: linear regression, which can only draw straight lines; cubic and degree-9 polynomials; and three neural networks. Each network has two layers of 64 neurons, and they differ only in the activation function. An activation function is a small function that bends each neuron's output: ReLU turns negative values into 0, and Tanh squeezes values smoothly between −1 and 1.

### Results

![The functions learned by six models](/images/writings/learning-to-see/en/01-models.png)

*Figure 1: The functions learned by six models. The dashed line is the true function, grey dots are training data, and the grey band is the range never observed. The number in the corner is the error on fresh points inside the observed range (mean of 5 runs).*

The first thing that stands out is the bottom left, the network without an activation function. Despite having two layers, it draws exactly the same line as linear regression, with the same error of 0.527. Stack as many straight-line layers as you like, and the result is still a straight line. Layers only help when something between them bends.

The networks that do bend, ReLU and Tanh, match the true function almost perfectly within the observed range. Their errors are 0.004 and 0.003, an order of magnitude below the degree-9 polynomial's 0.032.

How does learning proceed? Here is the ReLU network as it trains.

![The ReLU network learning](/images/writings/learning-to-see/en/01-training.webp)

*Figure 2: The ReLU network during training. From a random start, the curve gradually takes shape.*

It begins as a nearly flat line, and within a few dozen updates the big wave appears. The small ripples come later. Splitting the prediction into the big wave and the small wave and measuring how much of each has been learned makes the order clear.

![The order in which the two waves are learned](/images/writings/learning-to-see/en/01-spectral.png)

*Figure 3: How much of the big wave and the small wave the prediction contains, inside the observed range. 1 means fully learned.*

The big wave was 90% learned after 40 updates, but the small wave took until update 260. Neural networks grasp the rough shape first and fill in the details later, a well-known tendency called spectral bias.

What happens inside the network? I plotted what the neurons in the last layer output for each x.

![Parts built by hidden neurons](/images/writings/learning-to-see/en/01-features.png)

*Figure 4: Eight outputs from the last hidden layer, the ones that vary most inside the observed range.*

Each neuron has a simple shape that bends in one or a few places. The output is a weighted sum of such parts, and complex waves are built from combinations of simple pieces.

### The Unobserved Range Is Not Predicted

In the grey band of Figure 1, the range never seen, no model reproduces the true function. The ReLU network extends a straight line, the Tanh network rises gently, and the degree-9 polynomial shoots off the chart. Errors in this range were 9.8 for ReLU and 580,000 for the degree-9 polynomial.

Neural networks are good at filling the gaps between data they've seen (interpolation), not at guessing beyond them (extrapolation). The function's periodic repetition wasn't learned, because the data held too few clues to it.

### Being Able to Represent Is Not Being Able to Learn

I also varied the number of neurons. Error inside the observed range was 0.24 with one layer of 4 neurons, 0.019 with 16, 0.0055 with 64, and 0.0030 with three layers of 64.

The universal approximation theorem says that with enough neurons, any continuous function can be approximated as closely as you like. But it only promises that such weights exist. It doesn't promise that training will find them, or that the network will behave correctly where it has seen no data. Being able to represent, being able to learn, and being able to generalize are separate questions.

## Experiment 2: Folding the World

### The Question

If red and blue dots spiral around each other on a sheet of paper, no single straight line can separate them. But if you may bend and stretch the paper, perhaps you can. Can a neural network learn that kind of change of viewpoint?

### What the Model Learned

I made data from two intertwined spirals. The classifying network ends in a layer with only two dimensions (a bottleneck), followed by a classifier that can only draw a straight line. So the network must rearrange the two classes in that final 2-D space until a straight line separates them. That 2-D space can be plotted directly, so we can watch how the network deforms the world.

### Results

I drew a grid in the original space and followed how the network maps it.

![The network deforming space](/images/writings/learning-to-see/en/02-transform.webp)

*Figure 5: Left, the original space; right, the network's final 2-D space. Grid lines and points are mapped through the same network. The dashed line is the classifier's boundary.*

![The 2-D space at several points in training](/images/writings/learning-to-see/en/02-before-after.png)

*Figure 6: Snapshots during training. The axes are rescaled to fit the spread of the points.*

Even before training, the spirals come through slightly warped. Around update 40, all the points get squashed onto a single curve; by update 120, the two classes are pulled to opposite ends of the space. In the end each spiral collapses to nearly a single point, and a straight line separates them perfectly. Nothing of the original intertwining remains.

What about the layers in between? They have 16 dimensions, so I projected them onto the two directions of greatest spread with principal component analysis (PCA). PCA only casts a shadow of the high-dimensional space onto a plane, so it isn't the space itself. To check, I also measured how well a straight line could separate the classes using each layer's representation.

![Representations layer by layer](/images/writings/learning-to-see/en/02-layers.png)

*Figure 7: The original space and each layer's representation. The number below is the accuracy of a linear classifier trained on that layer (mean of 5 runs).*

In the original space, a straight line reaches 65% accuracy. Layer 1 still shows the spiral, layer 2 starts to unwind it, layer 3 breaks it apart, and the last layer reaches 97%. The network folds the world a little at each layer until the spirals come apart.

The same happened with other data: concentric circles, moons, and XOR.

![Deformation for four datasets](/images/writings/learning-to-see/en/02-datasets.png)

*Figure 8: Top, the original space; bottom, the learned 2-D space.*

None of these can be separated by a straight line in the original space. For the concentric circles, a straight line gets 52%, no better than guessing. In every learned space, the classes end up where a straight line separates them.

### It Didn't Always Work

Not every run succeeded. Of five runs, one on the spirals stopped at 84% accuracy and one on XOR at 74%. Forcing everything through a narrow 2-D space means some starting points can't be folded well. A wide network of 128 neurons with no 2-D bottleneck reached nearly 100% on both datasets in all five runs.

### What's Interesting

The network doesn't memorize answers directly. It builds a representation in which the answer is easy, then makes a simple decision on top of it. In other words, it changes how the problem looks before solving it. This idea, learning representations, sits at the heart of deep learning.

## Experiment 3: Making a Map Without Seeing One

### The Question

If you'd never seen a map of a town but read many records of people moving around it, could you work out its shape?

### What the Model Learned

I made up a town. A west district and an east district sit on either side of a river, joined by two bridges, and a small village lies north of the east district at the end of a single road. There are 159 places in all, each given a meaningless ID like "P037".

![The made-up town and its travel logs](/images/writings/learning-to-see/en/03-map.png)

*Figure 9: Left, the real town, never shown to the model. Right, examples of the travel logs the model receives.*

I generated logs of random walks, each step moving to a neighbouring place: walks of 40 steps, 20 from each place, 3,180 in total. The model receives only these sequences of IDs. It knows neither coordinates nor which places connect.

The model is Word2Vec, a method originally for learning word meanings from text by predicting which words appear around each word. Here place IDs are the words and walks are the sentences, an approach known as DeepWalk. Each place becomes a list of 16 numbers (a vector).

### Results

I projected the learned vectors to 2-D with PCA, removed differences of rotation, reflection, and scale (Procrustes analysis), and set them beside the real map.

![Place layouts before and after training](/images/writings/learning-to-see/en/03-learned.png)

*Figure 10: Left, the real town; middle, random vectors before training; right, after training. Lines show the real road connections, which the model never received.*

Points scattered at random before training split into three groups after training: west district, east district, and village. The two bridges sit between the districts and the road between the east district and the village. Without ever seeing a map, the model redrew the town's structure.

![The layout organizing itself](/images/writings/learning-to-see/en/03-epochs.webp)

*Figure 11: The layout of places organizing itself as training proceeds.*

Most of the layout formed during the first pass over the walks.

Staying in 16 dimensions, I searched for the places nearest a given place.

![Searching for nearby places](/images/writings/learning-to-see/en/03-query.png)

*Figure 12: The six places (circles) with the highest cosine similarity to the starred place in 16-D space.*

Searching from a bridge finds the places right by both riverbanks; searching from a place in the village or the west district finds its surroundings.

The numbers agree. Averaged over five runs:

| Measure | Trained | Random vectors |
| --- | ---: | ---: |
| Rank correlation between path distance and vector distance | 0.63 | 0.00 |
| Of the 4 nearest places by vector, share actually adjacent | 79% | 3% |
| Agreement between 3 clusters of vectors and the districts (ARI) | 1.00 | 0.00 |

*Table: Evaluation of the embedding. ARI is 1 for perfect agreement and 0 for chance.*

### What's Interesting, and What to Watch For

What the model learned isn't the map itself but a way of expressing which places tend to appear together. Expressing that relationship naturally produced a map-like layout.

But travel logs reveal only how places connect, not true distances or directions. In Figure 10 the village sits far from the east district because the single road is the only way in, not because it's physically far. During training, the rank correlation with path distance rose to 0.72 before settling at 0.63. I think that as the districts separate clearly, all far-apart pairs come to look equally far, so the vectors stop ranking how far.

## Experiment 4: Words Have Shapes

### The Question

"Dog" and "cat" are similar. Tokyo is to Japan as Paris is to France. Can a computer express such obvious meanings as lists of numbers?

### A. Learning From Made-Up Sentences

First I checked what happens when the model gets context but no meanings at all. I generated 60,000 short English sentences from templates, about animals, food, countries, cities, jobs, and verbs.

```text
two cats sleep in the forest
tokyo is the capital of japan
yesterday we swam
the pilot works at the airport
```

In these sentences a capital appears with its country, a plural after "two" or "many", a past tense after "yesterday". Not one sentence explains a meaning or a relationship. I trained the same Word2Vec as in experiment 3.

![Word layout learned from made-up sentences](/images/writings/learning-to-see/en/04-toy-space.png)

*Figure 13: The learned word vectors projected to 2-D with PCA.*

Animals, food, countries, cities, jobs, and verbs each gathered into their own group. Splitting the vectors into six clusters matched the categories perfectly in all five runs.

Next I checked whether relationships became directions. For example, compute "tokyo − japan + france" and find the nearest word: we're asking what is to France as Tokyo is to Japan.

![Accuracy of analogies](/images/writings/learning-to-see/en/04-toy-accuracy.png)

*Figure 14: Analogy accuracy (mean of 5 runs). Green: the answer was the right kind of word. Brown: the answer was exactly the right word. Grey: random vectors.*

The results were interesting in two ways. The answer was some capital, some plural, or some past tense 96–100% of the time (only the job-to-workplace analogy reached 56%). The kind of relationship is captured almost perfectly as a direction. But the exact matching word came up only 11–18% of the time. For instance, "cats − cat + horse" gave bears, not horses.

The reason lies in the made-up sentences. Every animal appears in exactly the same templates in the same way, so the context offers nothing to tell a cat from a horse. Words that can't be told apart get almost identical vectors. A model can't learn more than its data contains.

### B. Checking With Real Language

What about word vectors learned from huge amounts of real text? I used fastText vectors for Japanese and English, trained on Common Crawl (a large collection of web text) and Wikipedia, with 300 dimensions, keeping only the 200,000 most frequent words.

| Expression | Japanese, top answer | English, top answer |
| --- | --- | --- |
| Tokyo − Japan + France | Paris | Paris |
| summer − hot + cold | winter | winter |
| father − man + woman | mother | mother |
| doctor − hospital + school | teacher | teacher |
| kitten − cat + dog | puppy | — |
| cats − cat + horse | — | horses |
| walked − walk + swim | — | swam |
| king − man + woman | queen consort (queen is 2nd) | queen |
| sushi − Japan + Italy | sushi (another spelling) | pizza |

*Table: Word arithmetic. The three words in each expression are excluded from the answers. The Japanese column shows the Japanese results in translation; "—" marks expressions not tried in that language.*

Closeness is cosine similarity in the full 300 dimensions, not in a 2-D plot. On 16 country–capital pairs, analogy accuracy was 76% in English and 43% in Japanese. English plurals (10 pairs) reached 100% and past tenses (8 pairs) 96%.

Projecting countries and capitals to 2-D shows the relationship as a direction.

![Arrows for the country–capital relationship](/images/writings/learning-to-see/en/04-capitals.png)

*Figure 15: Country and capital pairs from the English word vectors, projected to 2-D with PCA. I chose 7 of 16 candidate pairs so the labels wouldn't overlap.*

The arrows from country to capital all point roughly the same way. "Is the capital of" is represented as a direction in the space.

I also made a demo where you pick a word and see its neighbours.

[▶ Walking around a word's neighbourhood (demo)](/demos/learning-to-see/words.html?lang=en)

### Failures and Bias

Word arithmetic doesn't always work. In Japanese, "sushi − Japan + Italy" returned another spelling of sushi, not pizza. The variants of sushi cluster so densely that a small step toward Italy couldn't escape them. And without excluding the words in the expression, the Japanese vectors returned one of those input words (such as "Tokyo" itself) as the top answer for six of the eight Japanese expressions I tried (the seven in the table plus "doctor − man + woman", discussed below). The word arithmetic examples you often see are results under these conditions.

I found bias too. In English, "doctor − he + she" returned nurse. In Japanese, "doctor − man + woman" returned a word meaning "female doctor". Word vectors learn how words are used in text, so they absorb the biases of society into the shape of the space.

### What's Interesting

No single number in a word vector carries meaning. Look at the 300 numbers one by one and you can't find the "capital-ness". Meaning appears in the relationships between vectors: distances and directions. Linguistics has the distributional hypothesis, that a word's meaning is determined by the contexts it's used in, and Word2Vec is that idea turned into a computation.

## Experiment 5: Predicting the Future Revealed Physics

### The Question

If we never teach a machine any physics, and only train it to predict what it will see next, will it capture how things move?

### What the Model Learned

I generated 12,000 short videos, 32 × 32 pixels, of a ball bouncing in a box, 24 frames each. Every video randomizes the ball's start position and velocity, the strength of gravity, how bouncy floor and walls are (the coefficient of restitution), and the ball's colour and size. Half the videos also have a grey wall in front that hides the ball.

The model has three parts: one turning an image into a list of numbers (a CNN), one remembering what happened over time (a GRU), and one drawing an image back from the numbers. The only goal is to predict the next frame. Position, velocity, and gravity are never given to the model; they're saved for evaluation only.

When predicting, the model sees only the first 8 real frames. After that, its own predicted frame becomes its next input. Once observation stops, the model must keep the ball moving in its head.

On the first attempt, the model drew no ball at all and predicted only the black background. The ball covers about 3% of the screen, so drawing only the background already gives a small error. So I weighted the error on ball pixels more heavily and retrained with a schedule that shows real frames every time at first and gradually makes the model rely on its own predictions. I trained twice with different random seeds; the numbers below give the range over both.

### Results

![Actual videos and the model's predictions](/images/writings/learning-to-see/en/05-rollout.webp)

*Figure 16: Top, actual videos; bottom, the model's predictions. The first 8 frames are observed; after that, the model continues on its own predictions.*

![Predictions after observation stops](/images/writings/learning-to-see/en/05-rollout-strip.png)

*Figure 17: Actual frames (top) and predictions (bottom) for one video. Green headings: observing. Red headings: running on its own predictions.*

After observation stopped, the model kept drawing the ball accelerating toward the floor, bouncing, and rising again, in the right colour. But the further ahead, the blurrier the ball becomes, stretched vertically. When unsure where the ball is, the model draws all the likely positions faintly at once.

I located the ball in each predicted frame and compared it with the true position.

![Position error after observation stops](/images/writings/learning-to-see/en/05-error.png)

*Figure 18: Steps since observation stopped, and the error in ball position (median). Right: videos with stronger gravity than any seen in training.*

Even 16 steps ahead, the model's error was 3.3–3.5 pixels, far below 13 pixels for assuming the ball keeps its last velocity, and 8.7 pixels for assuming it stays put. Constant velocity fails because gravity curves the path and the floor bounces the ball back. The model captures both.

On videos with stronger gravity than in training, the error 16 steps ahead was 3.8–3.9 pixels, only slightly worse.

### Position and Velocity Can Be Read From the Hidden State

What happens inside the model? While it watches a video, I took the GRU's hidden state (256 numbers) and checked whether a simple linear formula (a linear probe) can read off the ball's position and velocity at that moment. For comparison, I did the same with an untrained model of the same structure.

![Quantities readable from the hidden state](/images/writings/learning-to-see/en/05-probe.png)

*Figure 19: Left, how linearly each quantity can be read from the hidden state (R²; 1 is perfect). Right, vertical velocity read from the hidden state against the actual vertical velocity.*

In the trained model, position could be read with R² 0.96–0.99 and velocity with 0.82–0.83. In the untrained model, position reached 0.63–0.72 and velocity 0.16–0.45. Position is visible in a single image, so it's partly readable even without training. Velocity isn't; it only shows up by comparing frames. Training created components inside the model that represent velocity.

From the hidden state after 8 frames, gravity could be read with R² 0.32–0.39 (0.02–0.05 untrained), and bounciness with 0.48–0.50 (0.14–0.18 untrained). Less clearly than velocity, but the physical conditions of each video are partly reflected in the hidden state too.

![Trajectories of the hidden state](/images/writings/learning-to-see/en/05-latent.png)

*Figure 20: The hidden state while watching six videos, projected to 2-D with PCA. Colour shows the ball's height.*

For each video, the hidden state traces a single smooth curve, its colour shifting gradually with the ball's height. The images are separate grids of pixels, but the hidden state moves as a continuous "state of the ball".

### It Couldn't Track the Hidden Ball

What about when the ball is behind the wall?

![Predictions as the ball moves behind the wall](/images/writings/learning-to-see/en/05-occlusion.png)

*Figure 21: A ball moving behind the wall. Top, actual frames; bottom, the model's predictions of the next frame, with every real frame shown.*

The model drew the ball on top of the wall. It remembers that a ball is there even when hidden, but it doesn't draw it as hidden behind the wall.

In numbers, while the ball was hidden, its horizontal position could still be read with R² 0.95, but vertical position only 0.41–0.44 and vertical velocity 0.27–0.28. When the ball re-emerged, the model's median error was 4.1–4.4 pixels, no better than simply answering the last position it was seen (about 4.0 pixels). This model couldn't keep moving the ball correctly while it was out of sight.

### What's Interesting, and What to Watch For

The goal, predicting the next image, never mentions position or velocity. Yet predicting the future well is helped by capturing the state behind the current image: where the ball is, which way it's going, and how fast. Training created that state inside the model.

But we can't say it "understood the laws of physics". Velocity could be read, but gravity only weakly, the hidden ball couldn't be tracked, and predictions blur. What the model has is an approximate representation that helps predict how a ball moves in this box.

## Experiment 6: AIs Without Language Start Talking

### The Question

If two AIs with no language are given a task they can only solve together, will they invent a system of symbols?

### What the Models Learned

I set up two small neural networks, a Sender and a Receiver.

The objects are 48 shapes, each a combination of colour (red, blue, green, yellow), shape (circle, triangle, square, star), and size (small, medium, large). Each round, the Sender sees one shape and sends a message of three symbols, each one of eight letters A–H. The Receiver sees five candidate shapes and must pick the one the Sender saw, using only the message.

No person defined what any symbol means. The two networks train together, guided only by whether the Receiver picked correctly. Eight of the 48 combinations were kept out of training entirely.

Choosing one symbol out of several can't be differentiated, so it can't be learned directly. I used Gumbel-Softmax, which smoothly approximates the choice during training.

### Results

Before training, accuracy was 21%, no better than guessing among five (20%). After training, all five runs reached 100% on the shapes used in training.

![The messages that emerged](/images/writings/learning-to-see/en/06-messages-clearest.png)

*Figure 22: Messages the Sender used after training. Black outlines mark combinations never seen during training. Of five runs, this is the one where symbol positions line up most clearly with attributes.*

Looking at the messages, patterns emerge. The first letter tends to change with size (B, C, D, A, …), the second with shape (F, G, B, …), and the third with colour (C, H, F, …). Nobody designed it, yet a scheme in which each position handles colour, shape, or size has partly appeared.

![Messages changing during training](/images/writings/learning-to-see/en/06-evolution.webp)

*Figure 23: Messages changing during training (a different run).*

Before training, the 48 shapes received only 19 distinct messages. As training went on, assignments switched again and again, and by update 4,000 there were 45 distinct messages. After that, fewer and fewer shapes switched, and the system settled.

### Is It Really a Compositional Language?

Here caution is needed. The figure above shows the run with the clearest structure. For all five runs, I measured with mutual information how much each symbol position determines colour, shape, and size.

![Symbol positions and attributes](/images/writings/learning-to-see/en/06-mi.png)

*Figure 24: Mutual information between each symbol position and each attribute. 1 means the symbol at that position alone determines the attribute.*

Some runs had a position that almost fully named one attribute (values above 0.9); in others, every position mixed several attributes a little. What emerged was not a tidy system of combinable parts like human language, but a system that is partly compositional.

Even so, on the eight shapes never seen in training, accuracy averaged 80% across five runs (76–84%). The messages carry over, to a degree, to unseen combinations.

I also compared message lengths and vocabulary sizes.

![Accuracy and compositionality by setting](/images/writings/learning-to-see/en/06-settings.png)

*Figure 25: Accuracy and a compositionality measure (topsim) for different vocabulary sizes and lengths. Dots are individual runs. Topsim measures whether similar shapes get similar messages; closer to 1 means more compositional.*

With eight symbols and a single position, 48 shapes can't all be distinguished, and accuracy stopped at 77%. More interesting is the setting with 48 symbols and one position. Giving every shape its own symbol would score perfectly, yet only about 14 symbols were used on average, and accuracy was 88%. Having room to express something doesn't mean training will use it.

### What's Interesting

Nobody designed the meaning of the symbols, yet rules that make communication work emerged. It's an example of unexpected structure arising from a simple goal: the Receiver just has to pick correctly. But the system that emerged is not human language. Something that looks like language need not work the way ours does.

## Experiment 7: A Picture Grows From a Single Cell

### The Question

A living body takes shape from a single cell, with no designer overseeing the whole. Each cell can only know its surroundings. Can a complex shape be made from small local rules alone, with nothing in control of the whole?

### What the Model Learned

I implemented Neural Cellular Automata. Each square of a 56 × 56 grid is a "cell" holding 16 numbers: colour (red, green, blue), opacity, and 12 hidden internal values.

At each update, every cell looks only at itself and its 8 neighbours, and a small neural network computes how its state should change. Every cell uses the same network, and update timing is randomly staggered. At the start, only the centre cell is alive; the rest is empty.

What's learned is just that network's weights: the local rule "if my surroundings look like this, change myself like that". The goal was to approach a target picture, a small flower, after a few dozen updates. I drew the flower myself from circles and lines to avoid using anyone's artwork. During training I also deliberately erased parts of the grown flower, so the rule also learned to restore it.

### Results

![A flower growing from a single cell](/images/writings/learning-to-see/07-grow-regen.webp)

*Figure 26: A flower grows from one cell in the centre, and after part of it is erased, it regains its shape (output of the trained model).*

![The flower growing](/images/writings/learning-to-see/en/07-growth.png)

*Figure 27: The state at several update counts, and the target.*

It starts as a single dot, and around update 20 it's still a blob of mixed colours. By update 45 there are petals and leaves, and by update 90 it's almost indistinguishable from the target. The error fell from 0.079 for an empty canvas to 0.0003–0.0006 by update 100.

![Regrowth after erasing part of the flower](/images/writings/learning-to-see/en/07-regen.png)

*Figure 28: Regrowth after erasing a disc near the centre of the grown flower.*

After erasing a disc from the centre of the flower, the remaining cells filled it back in from the edges, and the shape returned in about 80 updates. In all 8 runs, the error 300 updates later was back to its level before the damage. Erasing the right half also recovered in all 8 runs.

No cell knows what the whole flower looks like. Each knows only itself and its neighbours. Yet together they form the flower, and rebuild it when it's damaged. No person specified where any cell goes or what it does. We gave only the target and the training goal; training found the local rule that achieves it.

I also made a demo you can run in the browser. Drag across the flower to erase part of it.

[▶ A flower grown from a single cell (demo)](/demos/learning-to-see/nca.html?lang=en)

### What Didn't Work

It isn't all-powerful. When I erased the bottom half, the stem and leaves together, only 3 of 8 runs recovered; the rest stopped with leaves or stem missing. When too much is erased and no cells remain to give a clue, it can't always rebuild.

I also checked what happens when it keeps running.

![Error over many updates](/images/writings/learning-to-see/en/07-curve.png)

*Figure 29: Error from the target over updates (median of 8 runs, log scale).*

![Flowers after many updates](/images/writings/learning-to-see/en/07-runs.png)

*Figure 30: Top, update 200; bottom, update 2,000. Update timing is random, so every run differs slightly.*

Up to update 1,000 the error stays almost flat and the shape holds. Past about update 1,300, though, the error creeps up, and by update 2,000 small smudges appear around the leaves. Run far beyond what it experienced in training, and the rule that keeps the shape starts to fray.

### What's Interesting, and What to Watch For

This experiment doesn't reproduce biological development. These cells are nothing like real cells, and giving a target picture from outside is unlike biology. It's a computational model of self-organization: a whole shape arising from local rules.

Even so, it's striking that with no central controller, training can find rules that build a whole shape, keep it, and repair it.

## Experiment 8: Machines Have Illusions Too

### The Question

So far we've watched machines represent the world well. But is the representation they acquire the same as the way people see?

### A. Changes People Barely Notice Flip the Answer

I trained a small image classifier on handwritten digits (MNIST). It gets 98% of 5,000 test images right.

To these images I added a very small change in the direction that makes the model most likely to fail. Each pixel may change by at most 0.2, on a scale where black to white is 1. Such images are called adversarial examples. The direction comes from differentiating the model's error (FGSM, and PGD, which repeats that 20 times). I only attacked models I trained myself for this experiment.

![Adversarial examples](/images/writings/learning-to-see/en/08-adversarial.png)

*Figure 31: Top, the original image and prediction; middle, the change added (red brighter, blue darker); bottom, the changed image and prediction. Parentheses show the model's confidence.*

The changed images have a faint grey grain, but people still read the original digits. The model, however, called all eight a different digit, with 94–100% confidence. A 7 became a 3; a 0 became a 6.

![Size of the change and accuracy](/images/writings/learning-to-see/en/08-epsilon.png)

*Figure 32: Maximum change per pixel and accuracy (mean of 3 runs; band shows min to max).*

With targeted changes of 0.2, accuracy fell to 2%. Yet changes of the same size in random directions left accuracy at 98%. The model isn't fragile to noise in general. It is extremely fragile to tiny changes in particular directions.

### B. It Was Looking at the Background, Not the Shape

Next I built a model to tell circles from squares. In its training data, though, circles were always on blue backgrounds and squares always on red.

![Training data and test data](/images/writings/learning-to-see/en/08-shortcut-data.png)

*Figure 33: Top, training data. Middle and bottom, test data: middle with background colours reversed, bottom on grey.*

Tested with the same pairing as in training, accuracy was 100%. With the background colours reversed, it was 0%: every circle on red was called a square. On grey it was 49%, no better than chance. The model ignored shape entirely and judged by background colour alone.

I repeated the experiment while varying how often background colour and shape matched.

![Accuracy by match rate](/images/writings/learning-to-see/en/08-shortcut-accuracy.png)

*Figure 34: Accuracy by how often background colour matched shape in training (mean of 5 runs; dots are runs).*

Even at a 99% match, with one circle in a hundred drawn on red, reversed-background accuracy stayed at 0%. Lowering the match to 95% brought reversed-background accuracy to 95%. With random backgrounds in training, every test was close to 100%.

I visualized where the model attends using the gradient with respect to the input.

![Where the models attend](/images/writings/learning-to-see/en/08-saliency.png)

*Figure 35: Pixels the decision is most sensitive to, for images with reversed backgrounds. Brighter is more sensitive.*

The model trained with a 100% match responds across the whole image, that is, to the background. The model trained with random backgrounds responds to the outline of the shape.

### What's Interesting

Machines don't necessarily learn the meaning people intend. If the data holds a clue that helps prediction, they use it, whether it's the shape or the background colour. This is called shortcut learning. Adversarial examples likewise show that models decide based on clues different from ours.

Being able to build its own representation of the world means a model can build one unlike ours. That's exactly why we need to check what the representation is based on.

## What the Eight Experiments Show

Here are the eight experiments, listed by the goal each model was trained on and the structure that appeared.

| Experiment | Training goal | Structure that appeared |
| --- | --- | --- |
| 1 | Fit a curve to points | Simple bent parts, and their combinations |
| 2 | Separate two classes | A deformation of space that unwinds the spirals |
| 3 | Predict the next place in a walk | The layout of districts, bridges, and road |
| 4 | Predict words in sentences | Clusters of meaning, and directions for relationships |
| 5 | Predict the next frame | A hidden state representing position and velocity |
| 6 | Let the Receiver pick the shape | A partly compositional system of symbols |
| 7 | Get close to the target picture | A local rule, seeing only neighbours, that builds, keeps, and repairs the shape |
| 8 | Classify shapes or digits | Reliance on background colour, and sensitivity to directions people can't see |

In every experiment, the goal was simple: predict something, or get close to something. The layout of districts, the direction toward capitals, the division of labour among symbols: none of these were written into the goal. They emerged from training as representations that helped reach it.

Yet, as experiment 8 shows, those representations need not match how people see. The bias in experiment 4 and the partial compositionality in experiment 6 show the same thing from other angles. A model represents the world with whatever the data and the goal allow it to use.

## Conclusion

Computers were machines that calculated on representations people chose. Deep learning lets them build the representation itself from data.

Sometimes that representation overlaps closely with human intuition, like the town map drawn from travel logs or the arrows pointing to capitals. Sometimes it's nothing like ours, like the classifier that only looked at background colour, or the model that misread digits after tiny changes.

Both come from the same mechanism. That's what makes it fascinating, and why it deserves careful attention. Mathematics, language, space, time, relationships: I think of deep learning as a computational technique for representing them in new forms.

### References

- George Cybenko. "Approximation by Superpositions of a Sigmoidal Function." Mathematics of Control, Signals and Systems, 1989.
- Nasim Rahaman et al. "On the Spectral Bias of Neural Networks." ICML, 2019.
- Christopher Olah. "Neural Networks, Manifolds, and Topology." 2014. [https://colah.github.io/posts/2014-03-NN-Manifolds-Topology/](https://colah.github.io/posts/2014-03-NN-Manifolds-Topology/)
- Mingwei Li, Zhenge Zhao, Carlos Scheidegger. "Visualizing Neural Networks with the Grand Tour." Distill, 2020. [https://distill.pub/2020/grand-tour/](https://distill.pub/2020/grand-tour/)
- Bryan Perozzi, Rami Al-Rfou, Steven Skiena. "DeepWalk: Online Learning of Social Representations." KDD, 2014. [https://arxiv.org/abs/1403.6652](https://arxiv.org/abs/1403.6652)
- Tomas Mikolov, Kai Chen, Greg Corrado, Jeffrey Dean. "Efficient Estimation of Word Representations in Vector Space." 2013. [https://arxiv.org/abs/1301.3781](https://arxiv.org/abs/1301.3781)
- Zellig S. Harris. "Distributional Structure." Word, 1954.
- Edouard Grave, Piotr Bojanowski, Prakhar Gupta, Armand Joulin, Tomas Mikolov. "Learning Word Vectors for 157 Languages." LREC, 2018.
- Tolga Bolukbasi et al. "Man is to Computer Programmer as Woman is to Homemaker? Debiasing Word Embeddings." NIPS, 2016.
- David Ha, Jürgen Schmidhuber. "World Models." 2018. [https://arxiv.org/abs/1803.10122](https://arxiv.org/abs/1803.10122)
- Guillaume Alain, Yoshua Bengio. "Understanding Intermediate Layers Using Linear Classifier Probes." 2016. [https://arxiv.org/abs/1610.01644](https://arxiv.org/abs/1610.01644)
- Angeliki Lazaridou, Alexander Peysakhovich, Marco Baroni. "Multi-Agent Cooperation and the Emergence of (Natural) Language." ICLR, 2017.
- Eric Jang, Shixiang Gu, Ben Poole. "Categorical Reparameterization with Gumbel-Softmax." ICLR, 2017.
- Henry Brighton, Simon Kirby. "Understanding Linguistic Evolution by Visualizing the Emergence of Topographic Mappings." Artificial Life, 2006.
- Rahma Chaabouni et al. "Compositionality and Generalization in Emergent Languages." ACL, 2020.
- Alexander Mordvintsev, Ettore Randazzo, Eyvind Niklasson, Michael Levin. "Growing Neural Cellular Automata." Distill, 2020. [https://distill.pub/2020/growing-ca/](https://distill.pub/2020/growing-ca/)
- Christian Szegedy et al. "Intriguing Properties of Neural Networks." ICLR, 2014.
- Ian J. Goodfellow, Jonathon Shlens, Christian Szegedy. "Explaining and Harnessing Adversarial Examples." ICLR, 2015.
- Aleksander Madry et al. "Towards Deep Learning Models Resistant to Adversarial Attacks." ICLR, 2018.
- Robert Geirhos et al. "Shortcut Learning in Deep Neural Networks." Nature Machine Intelligence, 2020.
- Karen Simonyan, Andrea Vedaldi, Andrew Zisserman. "Deep Inside Convolutional Networks: Visualising Image Classification Models and Saliency Maps." ICLR Workshop, 2014.
- Yann LeCun, Léon Bottou, Yoshua Bengio, Patrick Haffner. "Gradient-Based Learning Applied to Document Recognition." Proceedings of the IEEE, 1998.

### Reproducing the Experiments, and Data

The code, training settings, and evaluation results (JSON) are in [experiments/learning-to-see on GitHub](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/learning-to-see). The README records the random seeds, settings, and steps to reproduce everything. External data: fastText word vectors (CC BY-SA 3.0) in experiment 4, and MNIST in experiment 8. All other data, and the target picture, are generated in code.
