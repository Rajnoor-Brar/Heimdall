
Audit restructure, decommissioning of heimdall <commands>, code hygiene and coherence.

conduct an audit and save into .plans/audit/<slug>
Goal of audit code health, code quality , code efficiency, modularity etc

Look for complicated convolutions of different parts that should just be independent but coordinated (for eg run plot stats report, ideally these should be independent subroutines that may or may not ask others to be run along or after them)

Recalculating or rederiving  or re-querying certain values within/across rountines or subroutines, that is just better off cached in temporary/scratch files or in memory

Logic as Data, Repetitive patterned or boilerplate blocks, Hardcoded values, parameters, key-value pairs, defaults, which are better off stored in toml yaml or jsons;

Single file that contain too much, especially functionality that need not be in same file,

dead code, improper progress tracking especially where it really doesnt cost much especially when compared to value of knowledge, long conditional chains where they dont have to be so

Over complicated or unintuitive Command line interface, wildly different behavior of commands  (for eg plot should act on a run (AER) dir,  and only additional toml arg for specific plot and style options), functionality and features should be obvious and intuitive (good example is how runs exposes ability to pause, set jobs,resume, watch, dispatch etc), user must not have to remember so many commands and their args permutations and their unique interactions

Organisation of toml keys, whether there are unnecessary headers or subheaders, confusing nesting.

Proper schema vetting (also no legacy support, like file.schema option; scorched earth behavior)

Confusing, Insufficient or Poor vocabulary, (for eg, same word used for different concepts in code, or same concept with different words)


additionally,

• In built color pallets, matplotlib natives and heimdall native; (like a list of colors given to curves on first one served first basis, for eg Qualitative schemes in https://carto.com/carto-colors/ appended one after other in a list so more contrasty colors served first, then their slighty distinct variants , or various palettes from https://coolors.co/palettes/popular/contrast, https://coolors.co/palettes/popular/10%20colors ; possibly different presents for different needs, like distinction or similarity etc; https://coolors.co/colors/{red,orange,brown,yellow,green,turqoise,blue,violet,pink} for maximum constrast, pick each from these families, like sequences of different shade/toned rainbows. for addtional sources https://sashamaps.net/resources/20-colors/, https://seaborn.pydata.org/tutorial/color_palettes.html (as reference for colors, not to use seaborn)) : these are ideas, do not take them too seriously or rigidly.

• —-priority flag to go with —-queued-to , instead of last place, queue to just after currently live. Along with dispatch, also have “prioritise” to move up to first in queue

Unification of functionality of mpl and root, either both support a key or option, or neither does.

investigate possibility Support for matplotlib’s dpi, figuresize/pagesize, background and transparency, Aspect Ratios (of Plot pad and ratio pad separately)/ Tick density,symlog/logit scales, secondary axes (same axis with different unit type), bottom and left axis labels positions, Grids, font sizes and other adjustments. (in general, look whether we are utilizing matplotlib properly to reasonable extent, or are held back by ghost of rivet-mkhtml)

 queue<id> <n> of <N> be in top machine line, instead of status line (4) (lets fix some vocabulary.

watch rendering issues when too many points