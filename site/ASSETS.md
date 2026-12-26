# Assets

## Kickoff

The comparison uses six interactive posters. The illustrations, lettering treatments, football and grain are original to Whole Table. The local HTML fragments in `src/art` contain the artwork and controls. Each has a matching stylesheet in `public/art` and a static WebP for the collection. Keep the gallery numbers when editing the selection. Scarf colours follow alphabetical division order and have no statistical meaning.

The main pages reuse the illustrations without the poster controls. `public/art/motion.css` ties each opening to its own scroll timeline. Keep it external because the current build minifier combines `animation-timeline` with the animation shorthand, which breaks playback in Chromium. Reduced motion, short screens and browsers without timeline support get a still illustration. The printed pages omit it. In Switch play each of the ten letters has seven path shapes at each aspect ratio. Keep the contours of a letter together when editing its paths.

The display type and letter outlines use [Barlow Condensed Black](https://github.com/google/fonts/tree/main/ofl/barlowcondensed) ([licence](public/fonts/barlowcondensed.txt)). The text and navigation use [DM Sans](https://github.com/google/fonts/tree/main/ofl/dmsans) Regular and Bold ([licence](public/fonts/dmsans.txt)). Both are served locally under the SIL Open Font License 1.1.

## Typography studies

The three local studies use these upstream font files. Each family is licensed under the SIL Open Font License 1.1. The source links point to the font files and their copyright notices. The studies serve fonts locally.

| Study | Family | Source | Licence |
| --- | --- | --- | --- |
| A | Anton | [Anton Project](https://github.com/google/fonts/tree/main/ofl/anton) | [OFL](https://github.com/google/fonts/blob/main/ofl/anton/OFL.txt) |
| A | Archivo | [Omnibus-Type](https://github.com/google/fonts/tree/main/ofl/archivo) | [OFL](public/fonts/archivo.txt) |
| A and B | Fraunces | [Undercase Type](https://github.com/google/fonts/tree/main/ofl/fraunces) | [OFL](https://github.com/google/fonts/blob/main/ofl/fraunces/OFL.txt) |
| B | Source Serif 4 | [Adobe](https://github.com/google/fonts/tree/main/ofl/sourceserif4) | [OFL](public/fonts/source-serif-4.txt) |
| C | Doto | [Doto Project](https://github.com/google/fonts/tree/main/ofl/doto) | [OFL](https://github.com/google/fonts/blob/main/ofl/doto/OFL.txt) |
| C | Space Grotesk | [Florian Karsten](https://github.com/google/fonts/tree/main/ofl/spacegrotesk) | [OFL](https://github.com/google/fonts/blob/main/ofl/spacegrotesk/OFL.txt) |
| C | IBM Plex Mono | [IBM](https://github.com/google/fonts/tree/main/ofl/ibmplexmono) | [OFL](https://github.com/google/fonts/blob/main/ofl/ibmplexmono/OFL.txt) |

## Icons

The studies use [Git Compare Arrows](https://lucide.dev/icons/git-compare-arrows) and [Table 2](https://lucide.dev/icons/table-2) from Lucide. The [licence file](public/fonts/lucide.txt) includes Lucide's ISC notice and the MIT notice for icons derived from Feather. Table 2 is on the Feather list. The chart marks are original.
