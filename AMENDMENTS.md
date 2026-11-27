# Protocol clarifications before outcome scoring

28 November 2026, before fitting beliefs or computing any judge accuracy:

- The ambiguity set includes the nominal joint distribution alongside the 32 bootstrap blends. This makes the stated nominal ablation a member of every positive-gamma set and prevents an accidental exclusion of the fitted model.
- Secondary abstention operating points minimize development mean training-class-weighted error with abstentions charged the fixed loss 0.25, subject to the same mean verdict budget. Lower cost breaks ties, then smaller gamma and larger lambda. Forced-prediction operating points continue to maximize macro-criterion balanced accuracy. Both retained accuracy and coverage are reported; the secondary experiment has no separate success claim.
- Training-selected judge order uses macro-criterion balanced accuracy, then the fixed listed judge index. Majority prediction uses strict greater-than-half voting; an even vote count predicts zero. Prior prediction uses the training weighted-risk rule, with zero on ties. These rules are fixed before scoring.
