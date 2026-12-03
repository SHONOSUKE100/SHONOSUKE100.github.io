---
title: "How Machines Learn What Can't Be Written as a Formula: Bends, Cats, and Word Arithmetic"
locale: en
description: "What makes machine learning fascinating is that it can grasp things no formula defines, just from examples. I check this with three small experiments: approximating sin with bends, seeing where an image model looks at a cat, and doing arithmetic with word vectors."
publishedAt: 2026-12-04
category: "learning-data"
tags: ["machine-learning", "deep-learning", "embedding"]
draft: false
---

## Introduction

When generative AI comes up, the attention usually goes to what it can produce: essays, pictures, code. That is remarkable, but what fascinates me about machine learning sits a step earlier.

Computers used to handle only what people could write down as formulas or rules. Tax calculations and database queries both work because someone spelled out the procedure exactly. But the fact that a handwritten "A" is an "A", or that a photo shows a cat, is something people know without being able to write it as a formula or a rule.

Machine learning picks up these unwritable things from lots of examples. Put another way, it grasps the continuous texture of the world directly, without passing through definitions, which are discrete words. I feel a movement here from digital to analog, from machine to nature.

In this article I want to check that with three small experiments.

1. Draw the sin curve by combining bends.
2. See where an image recognition model looks in a photo of a cat.
3. Turn words into vectors and add and subtract them.

Here is the conclusion up front.

> Machine learning learns shapes instead of formulas. The positions of bends, the features of an image, the directions between words: these shapes organize themselves through training. And once something has become a shape, you can look at it, add it, and subtract it.

## From Bends to a Curve

### One Neuron, One Bend

First, let's see how a neural network represents a shape at all.

A neuron, the building block of a neural network, multiplies its input x by a weight w, adds a bias b, and passes the result through an activation function. ReLU, a common choice, simply turns negative values into 0.

```text
neuron output = ReLU(w × x + b)
ReLU(z) = max(0, z)
```

Plotted, this output is a straight line that bends once, at x = −b ÷ w. In other words, one ReLU neuron is one bend. A network's output is a sum of such bent lines, so all it can draw is a polyline.

Even so, adding more bends gets you closer to a curve. The next figure starts from a single straight line and adds one neuron at a time.

![Each neuron adds one bend](/images/writings/learning-without-formulas/en/neuron-parts.svg)

*Figure 1: Each neuron added puts one more bend in the line. The coefficients were chosen by hand for illustration, not learned.*

With just two bends, the shape of sin(x) already appears. With more bends, smoother curves should be possible too. In fact, the universal approximation theorem says that with enough neurons, a network can approximate any continuous function as closely as you like.

### More Neurons, Closer to the Curve

So what happens if, instead of placing the bends by hand, we let training decide? I built a one-hidden-layer network in plain NumPy to find out.

The input is 256 points from −π to π, the target is sin(x), and training minimizes the squared error between the two. I used the Adam optimizer for 20,000 updates and tried five sizes: 1, 2, 4, 8, and 32 neurons.

![More neurons bring the polyline closer to the curve](/images/writings/learning-without-formulas/en/neuron-count.svg)

*Figure 2: Networks with different numbers of neurons trained on sin(x). The dashed line is sin(x), the solid line is the learned polyline, and the dots are bends.*

| Neurons | Bends in range | Squared error |
| ---: | ---: | ---: |
| 1 | 1 | 0.1622 |
| 2 | 2 | 0.0344 |
| 4 | 3 | 0.0053 |
| 8 | 7 | 0.0005 |
| 32 | 24 | 0.00003 |

*Table: Number of neurons and error. A neuron whose bend falls outside −π to π acts as a straight line within the range.*

One neuron gives one bend, which is nowhere near the shape of sin. Two neurons can draw a single valley, and eight nearly match sin. With 32, you can't tell them apart by eye.

What's interesting is that the 32 bends aren't spaced evenly. Around x = 0, where sin is almost a straight line, there isn't a single bend between −0.4 and 0.3. Where the curve doesn't bend, no bends are needed. Training finds on its own where bends are worth placing.

### As Training Goes On, the Bends Move by Themselves

Here are snapshots of the 8-neuron network during training.

![As training goes on, the bends move by themselves](/images/writings/learning-without-formulas/en/training.svg)

*Figure 3: An 8-neuron network partway through training.*

The weights start random, so the polyline has nothing to do with sin, and its bends are bunched between 0 and 1.6. After 100 updates the peak has formed, after 500 the valley too, and by 2,000 the two nearly overlap. Along the way, the bends shift little by little, spreading out to where sin curves: the valley on the left and the peak on the right.

Nobody told the network where to put the bends. All training does is nudge the weights, a little at a time, in whichever direction makes the error smaller.

```python
# The core of training in sin_fit.py (simplified)
pre = np.outer(X, w1) + b1          # input to each neuron
h = np.maximum(0, pre)              # ReLU
err = h @ w2 + b2 - Y               # difference from sin
d = 2 * err / len(X)
dh = np.outer(d, w2) * (pre > 0)    # gradient flows only on the active side of each bend
grads = {"w2": h.T @ d, "b2": d.sum(), "w1": (dh * X[:, None]).sum(0), "b1": dh.sum(0)}
```

The key point is that moving a weight by 0.001 moves the output only a little. That makes the error differentiable, so we can tell which direction reduces it. A rule written as an if statement is either true or false, so it can't creep toward the right answer like this. Learning depends on this continuity.

The full code is in [sin_fit.py](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/learning-without-formulas/sin_fit.py).

### But sin Has a Formula

Still, sin(x) is a function with a formula. You don't need to learn it; you can just compute it. This experiment was about the mechanism. The real appeal of machine learning lies beyond it.

Nobody can write a formula that looks at a photo and decides "cat." Yet the very same mechanism, adding up bends and nudging them toward smaller error, scaled up enormously, can learn to recognize cats.

## Where Does the Model Look at a Cat?

### The Setup

What does an image recognition model rely on to tell a cat from other things? To find out, I visualized where a trained model looked when it made its decision.

I used ResNet-50 trained on ImageNet, a dataset of about 1.28 million images, with the weights that ship with PyTorch's torchvision (`IMAGENET1K_V1`). ImageNet has 1,000 labels, five of which are cats: tabby, tiger cat, Persian, Siamese, and Egyptian cat. In this article, the sum of those five scores is the "cat score." Likewise, the sum over the 118 dog breeds is the "dog score."

For the visualization I used Grad-CAM. At the model's last convolutional layer, the image has become a feature map 1/32 of its original height and width. Differentiating the cat score with respect to that feature map shows which features pushed the score up, and those are overlaid on the image. The redder a region, the more it counted toward "cat."

The photos are public domain or CC0 images from Wikimedia Commons. Sources are listed at the end of the article.

### It Looks at the Cat's Face

![Four cat photos with the evidence for the cat score overlaid](/images/writings/learning-without-formulas/cat-heatmaps.jpg)

*Figure 4: Grad-CAM for the cat score. Redder means stronger evidence.*

In all four photos, the reddest spot is the cat's face. A cat on a branch, a cat lounging in front of a rug, a Siamese on a table, a small cat on a floor: the backgrounds and sizes vary, yet the model finds the face every time. In the top right photo it also responds to the white front paw.

Nobody told the model to "recognize cats by their faces." All it was given were pairs of images and labels like "this is a tabby" and "this is a Siamese." Even so, training led it to the clue that faces are the way to tell cats apart.

### When a Cat and a Dog Share the Frame

What if one photo shows both a cat and a dog?

![A cat-and-dog photo with the evidence for the cat score and the dog score](/images/writings/learning-without-formulas/cat-and-dog.jpg)

*Figure 5: From left: the original photo, evidence for the cat score, evidence for the dog score.*

In the same photo, asking about the cat lights up the cat at the bottom right, and asking about the dog lights up the dog. The model isn't just pasting "cat" or "dog" on the whole photo; it can tell where in the photo the cat is and where the dog is.

That said, the evidence for the dog spills a little onto the cat's body behind the dog. The two animals overlap, and the coarse resolution of the feature map probably can't separate them.

### Its Most Confident Answer Wasn't a Cat

So far we've looked at where the cat score came from. But what label was the model most confident about for each photo?

| Photo | Top label | Five cat classes | All dogs |
| --- | --- | ---: | ---: |
| Cat on a branch | great grey owl 32% | 16% | 1% |
| Cat in front of a rug | prayer rug 22% | 4% | 6% |
| Siamese on a table | Siamese cat 43% | 49% | 5% |
| Cat on a floor | dining table 48% | 1% | 7% |
| Cat and dog | kelpie (a dog breed) 5% | 1% | 47% |

*Table: ResNet-50 predictions. Probabilities are softmax values per label.*

Only the Siamese photo had a cat breed as its top label. The cat in the tree became an owl, the cat in front of the rug became a rug, and the cat on the floor became a dining table. For the cat in front of the rug, the dog total is even slightly higher than the cat total.

I visualized the evidence for those labels as well.

![Evidence for the wrong labels](/images/writings/learning-without-formulas/wrong-labels.jpg)

*Figure 6: From left, Grad-CAM for great grey owl, prayer rug, and dining table.*

The evidence for "owl" was the cat's fluffy body and the branches around it: a richly furred creature perched among branches, typical of owl photos. "Prayer rug" looks at the patterned rug in the background, and "dining table" looks at the chair legs at the top of the frame.

This is less a mistake than a reflection of how ImageNet training works. Each ImageNet image carries a single label, so the model learns which thing in a photo is likely to be the label. With a rug pattern that prominent, answering "rug" is a reasonable reading.

In other words, the model has picked up not just cats themselves but context: where cats tend to appear in photos, and where owls do. A rule might say "a face with triangular ears means cat." The model instead holds a sense of what the whole photo "looks like."

### Don't Trust the Visualization Too Much

Grad-CAM heatmaps don't fully explain a model's decision. The last convolutional layer is only 1/32 the resolution of the image, so fine detail is lost, and different methods can highlight different regions for the same model.

A famous example of a model leaning on the background is the classifier that seemed to tell wolves from huskies but was actually looking at snow (Ribeiro et al., 2016). The owl and rug cases here are close cousins. What a model has learned isn't always what it appears to have learned.

The code is in [gradcam.py](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/learning-without-formulas/gradcam.py).

## Word Arithmetic

### Turning Words Into Vectors

After images come words. The meaning of a word can't be defined by a formula either. Look up "winter" in a dictionary and you'll find an explanation, but that explanation is made of other words.

In machine learning, a word is represented as a vector, a list of a few hundred numbers. I used the fastText word vectors published by Facebook's research team. They were trained on Common Crawl, a huge collection of web text, plus Wikipedia, with 300 dimensions for each language. I used only the 200,000 most frequent words for Japanese and English.

The training is simple: predict a word from the words around it. Words used in similar contexts, like "winter" in "cold winter morning" and "winter is cold," end up with similar vectors. Nobody teaches the model what any word means.

### Adding and Subtracting Words

Once words are vectors, you can add and subtract them. For example, compute "Tokyo − Japan + France" and look for the word closest to the result. Closeness is measured by cosine similarity, and, following convention, the three words in the expression are excluded from the candidates.

| Expression | 1st | 2nd |
| --- | --- | --- |
| Tokyo − Japan + France | Paris | Toulouse |
| Paris − France + Germany | Berlin | Munich |
| summer − hot + cold | winter | autumn |
| father − man + woman | mother | daughter |
| doctor − hospital + school | teacher | high-school |
| walk − walked + ran | run | running |
| king − man + woman | queen | princess |
| sushi − Japan + Italy | pizza | pasta |
| cat − kitten + puppy | dog | pup |

*Table: Results with the English word vectors.*

"Tokyo − Japan + France" gives Paris: we asked for France's equivalent of what Tokyo is to Japan. "summer − hot + cold" gives winter, and "doctor − hospital + school" gives teacher. Nobody taught the concepts of "capital," "season," or "workplace," yet the relationships show up as differences between vectors.

### Relationships Become Directions

Why does this work? I projected the vectors for countries and their capitals into two dimensions with principal component analysis.

![Country and capital word vectors projected into two dimensions](/images/writings/learning-without-formulas/en/capitals.svg)

*Figure 7: Seven country and capital pairs projected into two dimensions with PCA. I chose the seven pairs, out of sixteen candidates, so that the labels wouldn't overlap.*

The arrow from each country to its capital points roughly downward in every pair. The relationship "is the capital of" is represented as a particular direction in the vector space. So "Tokyo − Japan" extracts that direction, and adding it to "France" lands near Paris.

Squeezing 300 dimensions into two shows only one face of the space. Still, you can see that relationships of meaning have taken the shape of distances and directions.

### When It Doesn't Work

This arithmetic doesn't always work, though.

The English vectors turned "sushi − Japan + Italy" into pizza, but the Japanese vectors, given the same expression in Japanese, returned another spelling of sushi. The synonyms of sushi cluster so tightly in the Japanese space that a small step toward Italy wasn't enough to escape them. "Ramen − Japan + Korea" in Japanese gave tonkotsu and fried rice, relatives of ramen rather than Korean dishes. The shape of the space depends on the language and the data.

In Japanese, "king − man + woman" put "queen consort" first and "queen" second. A queen consort is the female counterpart in the sense of a king's wife, so it isn't entirely wrong.

One more caveat: the results above exclude the three words in each expression. Without that exclusion, the Japanese vectors returned one of the input words (for "Tokyo − Japan + France," Tokyo itself) as the top answer in seven of nine expressions. The English vectors did so in two of nine. The result of the arithmetic often stays right next to where it started. The word-arithmetic examples you often see are ones that worked under these conditions.

The code is in [word_arithmetic.py](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/learning-without-formulas/word_arithmetic.py).

## What Ties the Three Experiments Together

The three experiments have different subjects, but I think they show the same thing.

| Experiment | What was learned | The shape it takes |
| --- | --- | --- |
| sin | The shape of a curve | Positions of the bends |
| Cats | What a cat looks like (and the photo's context) | Feature maps of the image |
| Words | Relationships between words | Distances and directions in vector space |

In every case, the model holds no formula or rule. What it holds is a shape that training has organized. The space of internal representations that results from learning on data is called the latent space.

And inside the latent space, meaning appears as shape, so you can look at it, add it, and subtract it. That's why a cat's face rose up as a heatmap, and why "capital of" appeared as the direction of an arrow.

## The Limits of This View

Of course, it's unwise to take what we've seen here entirely at face value.

First, heatmaps and word arithmetic each show only one face of the latent space. Grad-CAM is coarse, and word arithmetic works or fails depending on the conditions. As with Figure 7, picking clean examples makes for a clean figure, which I learned firsthand while making it.

Second, a model learns the patterns in its training data. Just as it used the background context when looking at cats, it absorbs the data's biases too. Word vectors are known to carry social biases such as associations between occupations and gender (Bolukbasi et al., 2016).

Finally, a neural network is not a copy of the brain. Its parts are called neurons, but what they do is add up bends and reduce an error. Even so, what fascinates me is that stacking up that simple calculation turns things no formula can write into shapes.

## Conclusion

Programming with rules could only handle what people could put into words. Machine learning learns directly from examples the things people know without being able to say: what a cat looks like, what a word means.

As the sin experiment showed, the mechanism itself is simple: move bends a little at a time. Scaled up, it finds a cat's face and holds the relationship "capital of" as a direction. It grasps the world as continuous shapes instead of going through definitions, which are discrete words. That is the movement from digital to analog I feel in machine learning.

Next, I'd like to write about how images and words come to share one latent space, and about how AI is starting to find patterns in nature.

### References

- Kaiming He, Xiangyu Zhang, Shaoqing Ren, Jian Sun. "Deep Residual Learning for Image Recognition." CVPR, 2016.
- Ramprasaath R. Selvaraju et al. "Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization." ICCV, 2017.
- Marco Tulio Ribeiro, Sameer Singh, Carlos Guestrin. "\"Why Should I Trust You?\": Explaining the Predictions of Any Classifier." KDD, 2016.
- Tomas Mikolov, Wen-tau Yih, Geoffrey Zweig. "Linguistic Regularities in Continuous Space Word Representations." NAACL, 2013.
- Edouard Grave, Piotr Bojanowski, Prakhar Gupta, Armand Joulin, Tomas Mikolov. "Learning Word Vectors for 157 Languages." LREC, 2018.
- Tolga Bolukbasi et al. "Man is to Computer Programmer as Woman is to Homemaker? Debiasing Word Embeddings." NIPS, 2016.
- George Cybenko. "Approximation by Superpositions of a Sigmoidal Function." Mathematics of Control, Signals and Systems, 1989.

### Photo Credits

All photos are from Wikimedia Commons, with Grad-CAM heatmaps overlaid.

- [Brown tabby cat 2018 G1](https://commons.wikimedia.org/wiki/File:Brown_tabby_cat_2018_G1.jpg) (George Chernilevsky, public domain)
- [Domestic cat 2011 G02](https://commons.wikimedia.org/wiki/File:Domestic_cat_2011_G02.jpg) (George Chernilevsky, public domain)
- [Siamese-Cat Andreas-LischkaPixabay](https://commons.wikimedia.org/wiki/File:Siamese-Cat_Andreas-LischkaPixabay.jpg) (webandi, CC0)
- [Tabby Cat at a Cat Cafe (Taipei)](https://commons.wikimedia.org/wiki/File:Tabby_Cat_at_a_Cat_Cafe_(Taipei).jpg) (Battlesnake1, CC0)
- [Dog and cat, Arco, Madeira](https://commons.wikimedia.org/wiki/File:Dog_and_cat,_Arco,_Madeira.jpg) (Gerda Arendt, CC0)
