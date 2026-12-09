# Day 4 statistical analysis

Full-primary and matched-cohort results have separate denominators. Quality
estimates are conditional on acceptance. At each fixed rate, comparison
contrasts use matched covers whose requests were accepted by both methods.
Rates on the same cover are not independent observations.

The analysis reports mean, median, standard deviation, quartiles and
tail percentiles by class, method and rate. Primary confidence intervals
resample similarity groups and use each group's mean as the sampling
unit. In the matched cohort, each cover occupies a distinct similarity
group. Paired intervals use 2,000 bootstrap draws with seed 42.

Effect sizes are differences in measured units, with bootstrap intervals
reported descriptively. No hypothesis tests or multiplicity-adjusted
significance claims are made. The plotted method mean frontiers use
observed points only. They do not optimize any protocol setting on the
held-out data.

For paired MSE at 0.10 BPP, the local-uniform increment over the frozen
median-uniform method was +0.004616 (95% bootstrap interval
[0.002854, 0.006585]). The dual-uniform increment was +0.009646
([0.007597, 0.011951]). The local class-aware increment was +0.014043
([0.007270, 0.022755]). Each comparison includes all 36 matched groups.
