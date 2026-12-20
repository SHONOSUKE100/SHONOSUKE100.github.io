---
title: "How Machines See What Can't Be Written as a Formula: Cat Faces, Neuron Patterns, and the Textures of Nature"
coverId: "texture-features"
locale: en
description: "Inside an image model trained on photos, there is no definition of a cat or a leaf. Instead there is a vocabulary of patterns. I check this with three experiments: where a model looks in cat photos, what patterns individual channels respond to, and redrawing bark, leaves, and honeycomb from feature statistics alone."
publishedAt: 2026-12-04
category: "learning-data"
tags: ["machine-learning", "deep-learning", "visualization"]
draft: false
---

## Introduction

When generative AI makes the news, the focus is usually on its ability to write text or draw pictures. That is remarkable, but what I find fascinating about machine learning sits a little earlier than that.

Computers used to handle only what people could write down as formulas or rules. Tax calculations and database queries work because someone wrote out the procedure exactly. But the fact that a photo shows a cat, or that the surface of a trunk feels like bark, is obvious to people and impossible to write as a formula or rule.

Machine learning picks up these unwritable things just by being shown many examples. It grasps the continuous texture of the world directly, without going through the discrete language of definitions. I see in this a shift from digital to analog, from machine to nature.

In this article, I open up image recognition models that have already been trained on large numbers of photos, and use three experiments to see what is stored inside.

1. Visualize where a model looks when it judges a cat photo
2. Have the model draw the pattern that each of its channels responds to
3. Have the model redraw the textures of bark, leaves, and honeycomb using only the features it has learned

Experiments that train small models from scratch and watch the learning itself are collected in another article, "[Machines That Learn How to See the World](/writing/learning-to-see/)." This one is about looking inside models that have already grown large.

Here's the conclusion up front.

> A model trained on images contains no definition of a cat or a leaf. What it has instead is a vocabulary of patterns that builds up from lines and dots to scales, leaves, fur, and faces. The statistics of how that vocabulary combines are enough to redraw textures of nature that no formula can describe.

## Where Does the Model Look at a Cat?

### The Setup

What does an image recognition model rely on to tell a cat from other things? To find out, I visualized where a trained model looked when it made its decision.

I used ResNet-50 trained on ImageNet, a dataset of about 1.28 million images, with the weights that ship with PyTorch's torchvision (`IMAGENET1K_V1`). ImageNet has 1,000 labels, five of which are cats: tabby, tiger cat, Persian, Siamese, and Egyptian cat. In this article, the sum of those five scores is the "cat score." Likewise, the sum over the 118 dog breeds is the "dog score."

For the visualization I used Grad-CAM. At the model's last convolutional layer, the image has become a feature map 1/32 of its original height and width. Differentiating the cat score with respect to that feature map shows which features pushed the score up, and those are overlaid on the image. The redder a region, the more it counted toward "cat."

The photos are public domain or CC0 images from Wikimedia Commons. Sources are listed at the end of the article.

### It Looks at the Cat's Face

![Four cat photos with the evidence for the cat score overlaid](/images/writings/learning-without-formulas/cat-heatmaps.jpg)

*Figure 1: Grad-CAM for the cat score. Redder means stronger evidence.*

In all four photos, the reddest spot is the cat's face. A cat on a branch, a cat lounging in front of a rug, a Siamese on a table, a small cat on a floor: the backgrounds and sizes vary, yet the model finds the face every time. In the top right photo it also responds to the white front paw.

Nobody told the model to "recognize cats by their faces." All it was given were pairs of images and labels like "this is a tabby" and "this is a Siamese." Even so, training led it to the clue that faces are the way to tell cats apart.

### When a Cat and a Dog Share the Frame

What if one photo shows both a cat and a dog?

![A cat-and-dog photo with the evidence for the cat score and the dog score](/images/writings/learning-without-formulas/cat-and-dog.jpg)

*Figure 2: From left: the original photo, evidence for the cat score, evidence for the dog score.*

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

*Figure 3: From left, Grad-CAM for great grey owl, prayer rug, and dining table.*

The evidence for "owl" was the cat's fluffy body and the branches around it: a richly furred creature perched among branches, typical of owl photos. "Prayer rug" looks at the patterned rug in the background, and "dining table" looks at the chair legs at the top of the frame.

This is less a mistake than a reflection of how ImageNet training works. Each ImageNet image carries a single label, so the model learns which thing in a photo is likely to be the label. With a rug pattern that prominent, answering "rug" is a reasonable reading.

In other words, the model has picked up not just cats themselves but context: where cats tend to appear in photos, and where owls do. A rule might say "a face with triangular ears means cat." The model instead holds a sense of what the whole photo "looks like."

### Don't Trust the Visualization Too Much

Grad-CAM heatmaps don't fully explain a model's decision. The last convolutional layer is only 1/32 the resolution of the image, so fine detail is lost, and different methods can highlight different regions for the same model.

A famous example of a model leaning on the background is the classifier that seemed to tell wolves from huskies but was actually looking at snow (Ribeiro et al., 2016). The owl and rug cases here are close cousins. What a model has learned isn't always what it appears to have learned.

The code is in [gradcam.py](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/learning-without-formulas/gradcam.py).

## What Do the Neurons Respond To?

### Change the Image, Not the Model

Grad-CAM tells us where the model looked in a given photo, but it only reveals what the model holds within the range of photos we happen to have. So this time we flip it around: freeze the model and train the image instead.

Each intermediate layer of the model has hundreds of feature detectors called channels. We pick one channel and gradually rewrite the input image so that the channel's output grows. The starting point is plain noise. It is exactly the same differentiation used to learn the weights, pointed at the pixels instead. This technique is called feature visualization, and Olah and colleagues described it in detail in 2017.

Moving pixels directly tends to produce fine noise that means nothing to a human, so I added two tricks:

- Represent the image by its frequency components rather than pixels, so that low frequencies move more easily
- At every step, shift, scale, and rotate the image a little before feeding it to the model. Only patterns that keep the channel active despite these shifts survive

The model is GoogLeNet (Szegedy et al., 2015), a well-known image recognition network, with ImageNet weights from torchvision. I chose four layers from shallow to deep and picked four channels from each at random, so as not to pick the ones that make pretty pictures. Each image was updated 512 times.

### Shallow Layers See Lines and Dots; Deep Layers See Parts of Things

![Patterns that channels in four GoogLeNet layers respond to](/images/writings/learning-without-formulas/feature-vis-layers.jpg)

*Figure 4: Images drawn from noise so that each channel's output grows. From top to bottom, shallow (inception3a) to deep (inception5a) layers. Channels were picked at random.*

In the shallowest layer at the top, simple patterns repeat across the whole image: fine dots, diagonal stripes, and grids. In the second row come spiky round clusters, scale-like patterns of overlapping fans, and eyeball-like spheres. The third row shows long blades like grass, folded cloth, and leaf shapes like maple leaves. In the deepest layer at the bottom, fur, what look like animal faces, and something like woven baskets blend together.

From shallow to deep, the patterns grow larger and more concrete. Nobody wrote "first detect stripes, then combine them into scales." A vocabulary of patterns builds up layer by layer from nothing but the goal of predicting 1,000 labels.

The numbers back this up. With a plain grey image, each channel's mean output was between 0 and 1.7. With the drawn images, 15 of the 16 channels rose to between 4.6 and 17.

One channel, at the bottom right (channel 676 of inception5a), stayed grey and drew nothing. Its output on the grey image was exactly 0, and it stayed at 0 from start to finish. ReLU sets every negative input to 0, so no gradient flows where the output is 0, and there's nothing to push the image with. I left it in the figure as an example of what didn't work.

### The Same Pattern Every Time

We should also check that the drawn images aren't accidents of the noise. I drew the same channels again, starting from different random noise.

![The same channels drawn from two random seeds](/images/writings/learning-without-formulas/feature-vis-seeds.jpg)

*Figure 5: The top and bottom rows draw the same channels starting from different noise. From left, the first channel of each layer.*

The positions and arrangement change, but the patterns themselves are almost the same between the rows. The spiky round clusters in the second column and the grassy thicket in the third arrive at the same thing from different starting points. For all 16 channels, the outputs from the two seeds differed by at most 1.2. The drawn patterns seem to be properties of the channels, not accidents.

### Drawing a "Cat"

Finally, instead of an intermediate layer, I drew an image that raises the output score for "tabby." For comparison, I also drew "goldfinch" and "daisy."

![Images drawn to raise the tabby, goldfinch, and daisy scores](/images/writings/learning-without-formulas/feature-vis-classes.jpg)

*Figure 6: From left, images drawn to raise the tabby, goldfinch, and daisy scores.*

The tabby image is scattered with striped fur and many cat faces. Faces with pointed ears and eyes appear all over the image, in every orientation and size. Goldfinch produced small yellow-and-black birds, and daisy produced white petals.

This is not the model's idea of "a photo of a cat." The cat faces aren't gathered in one place, and the bodies don't connect properly. What the model has is not a whole picture of a cat but a collection of parts that raise the cat score. That matches how Grad-CAM concentrated on the cat's face in Figure 1.

The code is in [feature_vis.py](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/learning-without-formulas/feature_vis.py).

## Redrawing Nature's Textures from Feature Statistics

### Can "Bark-ness" Be Written as a Formula?

Tree bark, hedge leaves, ripples on water, honeycomb, lichen on rock. You recognize these textures at a glance, but writing down "what bark is" as a formula is hard.

Part of it can be written as a formula, though. The classic approach is the power spectrum: how strong each frequency is when the image is split into frequency components. Whether there are many fine or many coarse patterns, and which way the stripes run, show up there. If you keep the power spectrum and randomize only the phases (the offsets of each component), you get a different image with the same statistics as the original photo.

The other approach uses the features of a trained model. In 2015, Gatys and colleagues passed photos through the image recognition model VGG-19 and used how strongly each pair of channels in a layer fires together (the Gram matrix) as a description of texture. Starting from noise and rewriting the image until its Gram matrices match the photo's yields a different image with the same texture. In effect, it imitates which patterns from a vocabulary like the one in Figure 4 appear together, and in what proportions.

### Comparing Three Methods

I had three methods redraw the textures of five nature photos.

| Method | Description of texture |
| --- | --- |
| Spectrum | The photo's power spectrum (a statistic you can write as a formula) |
| Untrained VGG | Gram matrices of a VGG-19 with random weights |
| Trained VGG | Gram matrices of an ImageNet-trained VGG-19 |

The untrained VGG is there to separate two explanations: is it the features learned in training that matter, or just the shape of a network of stacked convolutions? Networks with random weights are known to draw textures to some extent (Ustyuzhaninov et al., 2017).

Each photo was resized so its short side was 512 pixels, and the top-left 256 × 256 pixels were cut out. Optimization used L-BFGS for up to 500 iterations. Each method was run three times with different random seeds.

First, here is the trained VGG redrawing the leaves, partway through.

![Leaf texture emerging from noise](/images/writings/learning-without-formulas/texture-progress.jpg)

*Figure 7: Matching the trained VGG's Gram matrices, partway through. From left: the starting noise, then after up to 20, 60, 160, and 500 iterations.*

It starts as colored noise, but after about 20 iterations small leaf shapes already cover the image. From there the leaves grow larger and the colors settle, and after 500 iterations it has become a thicket of glossy, overlapping leaves. Every leaf is in a new arrangement that appears nowhere in the original photo.

Near the middle of the image, though, a greyish, translucent patch appears partway through and never goes away. The optimization seems to have gotten stuck there.

### Leaves and Honeycomb Show the Biggest Gap

Here are the results for all five photos.

![Five nature photos and their textures redrawn by three methods](/images/writings/learning-without-formulas/texture-grid.jpg)

*Figure 8: From top: bark, hedge leaves, water, honeycomb, lichen. From left: the original photo, spectrum, untrained VGG, trained VGG. All with random seed 0.*

The difference is clearest for leaves and honeycomb. The leaves redrawn from the spectrum form a mottled green pattern but have no leaf shapes at all. The untrained VGG also produced a grainy cluster of green dots. Only the trained VGG draws glossy oval leaves, shadows included. For the honeycomb, too, only the trained VGG produced rows of hexagonal cells.

The trained VGG's results aren't perfect either. The honeycomb's hexagons are warped in places and merge with their neighbors, and the leaf image has a few greyish, translucent regions.

Bark and lichen, on the other hand, are textures dominated by fine graininess, so the three methods look similar to the eye.

### Measuring with a Different Model

Visual impressions alone aren't very reassuring, so I compared numbers as well. I passed each redrawn image and the original photo through a different model (ResNet-50) and measured how far apart the feature distributions were in its first three stages. The distance is the sliced Wasserstein distance; smaller means closer to the original. Measuring with the VGG used for redrawing would be grading its own homework, so the evaluation uses a separate model.

As a reference, I also measured the distance for a second 256 × 256 crop from the bottom right of the same photo, which was never used for redrawing. This is how far apart real photos get just by being taken from a different spot.

| Photo | Spectrum | Untrained VGG | Trained VGG | Another spot in the same photo |
| --- | ---: | ---: | ---: | ---: |
| Bark | 0.32 | 0.22 | **0.20** | 0.21 |
| Hedge leaves | 0.52 | 0.54 | **0.20** | 0.11 |
| Water | **0.33** | 0.95 | 0.42 | 0.60 |
| Honeycomb | 0.55 | 0.71 | **0.34** | 0.21 |
| Lichen | 0.29 | 0.41 | **0.24** | 0.13 |

*Table: Distance to the original photo measured with ResNet-50 features (smaller is closer). Means over three seeds; the largest standard deviation across seeds was 0.016.*

For four of the five photos, the trained VGG came closest to the original. For the leaves in particular, its distance (0.20) is less than half that of the spectrum (0.52) or the untrained VGG (0.54). For bark, it got as close as another spot in the same photo (0.21).

For leaves, honeycomb, and lichen, though, it is still farther away than another spot in the same photo. It hasn't reached the point of being indistinguishable from the real thing.

The untrained VGG was closer than the spectrum for bark but farther for the other four. The shape of the network alone can draw fine graininess, but drawing coherent shapes like leaves and hexagons takes the features learned in training.

### Water Could Be Written as a Formula

The exception was water. For water alone, the spectrum came closest (0.33).

On reflection, this makes sense. Ripples on water are close to a superposition of waves of many directions and wavelengths. Describing an image by its frequency components is exactly suited to that kind of thing. What can be written as a formula works better when written as a formula.

That said, this water photo changes a lot from place to place, from large waves in the foreground to fine ones in the distance. That's why another spot in the same photo is 0.60 away, farther than the redrawn images, and why the reference isn't very reliable for this photo. The untrained VGG (0.95) turned the water into a blue-and-brown mottle, the worst breakdown among the five photos.

The code is in [texture.py](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/learning-without-formulas/texture.py).

## What Ties the Three Experiments Together

The three experiments look inside trained models from different directions.

| Experiment | How it looks | What it showed |
| --- | --- | --- |
| Grad-CAM | Fix the photo, trace the evidence for the decision | The cat's face, plus context like owls and rugs |
| Feature visualization | Fix the model, draw the image it responds to | Patterns building from lines and dots to scales, leaves, fur, and faces |
| Texture redrawing | Imitate only the statistics of how patterns combine | Leaf and honeycomb shapes that the formula couldn't draw |

In every case, the model holds no definition of a cat or a leaf. What it has is a vocabulary of patterns shaped by training, and the ways they combine. Once that vocabulary exists, it can be used both to tell cats apart and to draw a thicket of leaves it has never seen.

A model trained only to predict labels also becomes a tool for drawing the textures of nature. That's where I feel the breadth of what learning picks up.

## The Limits of This View

Of course, it's a mistake to take what we saw here at face value.

First, every visualization looks at only a tiny part of the model. Grad-CAM is coarse, and feature visualization looked at just 16 of the hundreds of channels. A single channel can respond to several unrelated patterns (Olah et al., 2017). A drawn image isn't everything about a channel.

The look of feature visualizations also depends heavily on our tricks: the frequency representation, the shifts and rotations. Without them, the result is noise that means nothing to a human. Some of the beauty comes from our choices.

The ResNet-50 used to evaluate the textures was also trained on ImageNet, like the VGG. This doesn't measure whether a human would find the result realistic, and models trained on ImageNet may emphasize similar things.

Finally, what a model learns are the patterns in its training data. Just as it used background context when looking at cats, it picks up the data's biases as well.

## Conclusion

Programming by writing rules could only handle what people could put into words. Machine learning picks up, directly from examples, things people know without being able to put them into words: what makes a cat a cat, or a leaf a leaf.

Looking inside the model, that knowledge isn't stored as definitions but as a vocabulary of patterns that builds up from lines to faces and leaves. Things that can be written as a formula, like ripples on water, are fine as formulas, but the textures of a leafy hedge or a honeycomb could only be drawn with that vocabulary. Grasping the world as combinations of patterns, without going through definitions: that's the shift from digital to analog that I feel in machine learning.

### References

- Kaiming He, Xiangyu Zhang, Shaoqing Ren, Jian Sun. "Deep Residual Learning for Image Recognition." CVPR, 2016.
- Ramprasaath R. Selvaraju et al. "Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization." ICCV, 2017.
- Marco Tulio Ribeiro, Sameer Singh, Carlos Guestrin. "\"Why Should I Trust You?\": Explaining the Predictions of Any Classifier." KDD, 2016.
- Christian Szegedy et al. "Going Deeper with Convolutions." CVPR, 2015.
- Chris Olah, Alexander Mordvintsev, Ludwig Schubert. "Feature Visualization." Distill, 2017.
- Karen Simonyan, Andrew Zisserman. "Very Deep Convolutional Networks for Large-Scale Image Recognition." ICLR, 2015.
- Leon A. Gatys, Alexander S. Ecker, Matthias Bethge. "Texture Synthesis Using Convolutional Neural Networks." NIPS, 2015.
- Ivan Ustyuzhaninov, Wieland Brendel, Leon A. Gatys, Matthias Bethge. "What Does It Take to Generate Natural Textures?" ICLR, 2017.
- Julien Rabin, Gabriel Peyré, Julie Delon, Marc Bernot. "Wasserstein Barycenter and Its Application to Texture Mixing." SSVM, 2011.

### Photo Credits

All photos are from Wikimedia Commons. The cat photos have Grad-CAM heatmaps overlaid; the texture photos were resized and cropped.

- [Brown tabby cat 2018 G1](https://commons.wikimedia.org/wiki/File:Brown_tabby_cat_2018_G1.jpg) (George Chernilevsky, public domain)
- [Domestic cat 2011 G02](https://commons.wikimedia.org/wiki/File:Domestic_cat_2011_G02.jpg) (George Chernilevsky, public domain)
- [Siamese-Cat Andreas-LischkaPixabay](https://commons.wikimedia.org/wiki/File:Siamese-Cat_Andreas-LischkaPixabay.jpg) (webandi, CC0)
- [Tabby Cat at a Cat Cafe (Taipei)](https://commons.wikimedia.org/wiki/File:Tabby_Cat_at_a_Cat_Cafe_(Taipei).jpg) (Battlesnake1, CC0)
- [Dog and cat, Arco, Madeira](https://commons.wikimedia.org/wiki/File:Dog_and_cat,_Arco,_Madeira.jpg) (Gerda Arendt, CC0)
- [Pine tree bark texture](https://commons.wikimedia.org/wiki/File:Pine_tree_bark_texture.jpg) (Titus Tscharntke, public domain)
- [Green healthy seamless vegetation leaves foliage dense bush hedge texture](https://commons.wikimedia.org/wiki/File:Green_healthy_seamless_vegetation_leaves_foliage_dense_bush_hedge_texture.jpg) (Sisters.seamless, CC0)
- [Ripples in Calm Water at Lake Mead](https://commons.wikimedia.org/wiki/File:Ripples_in_Calm_Water_at_Lake_Mead_(e082fea3-1c90-4bf1-b543-00d8348e5c69).jpg) (Andrew Cattoir, Lake Mead National Recreation Area, public domain)
- [Apis florea nest closeup2](https://commons.wikimedia.org/wiki/File:Apis_florea_nest_closeup2.jpg) (Sean.hoyland, public domain)
- [Moss and lichen tileable](https://commons.wikimedia.org/wiki/File:Moss_and_lichen_tileable.jpg) (Coyau, public domain)
