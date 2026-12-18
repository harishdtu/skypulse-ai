# Audit results

## A and E by case

|Suite|Mode|Scenario|Correct / total|Verified actions (tasks)|Dispatch P50 ms|Calls|
|---|---|---|---:|---:|---:|---:|
|A|sequential|ambiguous|30/30|0|None|30|
|A|sequential|click|30/30|30|29.62|30|
|A|sequential|delayed|30/30|30|107.355|30|
|A|sequential|identical|30/30|30|29.993|30|
|A|sequential|interrupt_steps|30/30|30|47.448|90|
|A|sequential|invalid|30/30|0|None|30|
|A|sequential|layout|30/30|30|61.615|60|
|A|sequential|navigation|30/30|30|42.38|60|
|A|sequential|rapid|30/30|30|61.271|60|
|A|sequential|replace|30/30|30|43.285|60|
|A|sequential|scroll|30/30|30|41.566|30|
|A|sequential|stale|30/30|30|60.497|60|
|A|sequential|stop|30/30|0|None|30|
|A|sequential|text|30/30|30|39.087|30|
|A|sequential|timeout|30/30|0|None|60|
|A|optimized|ambiguous|30/30|0|None|30|
|A|optimized|click|30/30|30|28.364|30|
|A|optimized|delayed|30/30|30|105.694|30|
|A|optimized|identical|30/30|30|28.605|30|
|A|optimized|interrupt_steps|30/30|30|47.585|90|
|A|optimized|invalid|30/30|0|None|30|
|A|optimized|layout|30/30|30|59.727|60|
|A|optimized|navigation|30/30|30|29.362|60|
|A|optimized|rapid|30/30|30|60.513|60|
|A|optimized|replace|30/30|30|43.314|60|
|A|optimized|scroll|30/30|30|0.36|0|
|A|optimized|stale|30/30|30|59.062|60|
|A|optimized|stop|30/30|0|None|30|
|A|optimized|text|30/30|30|0.365|0|
|A|optimized|timeout|30/30|0|None|60|
|E|sequential|interrupt_steps|30/30|30|43.411|90|
|E|sequential|rapid|30/30|30|74.516|60|
|E|sequential|replace|30/30|30|41.57|60|
|E|sequential|stale|30/30|30|61.938|60|
|E|sequential|stop|30/30|0|None|30|
|E|optimized|interrupt_steps|30/30|30|44.321|90|
|E|optimized|rapid|30/30|30|69.976|60|
|E|optimized|replace|30/30|30|43.039|60|
|E|optimized|stale|30/30|30|59.607|60|
|E|optimized|stop|30/30|0|None|30|

![Sorted samples](distribution.svg)

## A median stages in milliseconds

### sequential

- copy 0.1 (330 samples)
- enqueue 0.01 (330 samples)
- first_token 28.749 (330 samples)
- grab 1.476 (330 samples)
- hash 0.195 (330 samples)
- jpeg 0.0 (330 samples)
- model 30.655 (330 samples)
- proposal 47.114 (330 samples)
- scheduler 0.021 (330 samples)
- validation 0.39 (330 samples)
- verification 1.825 (330 samples)

- click median 95% bootstrap interval 29.242 to 30.301 ms
- text median 95% bootstrap interval 28.652 to 40.486 ms
- scroll median 95% bootstrap interval 41.28 to 41.747 ms
- navigation median 95% bootstrap interval 29.816 to 43.004 ms
### optimized

- copy 0.096 (330 samples)
- enqueue 0.011 (330 samples)
- first_token 29.282 (270 samples)
- grab 1.443 (330 samples)
- hash 0.195 (330 samples)
- jpeg 0.0 (270 samples)
- model 30.684 (270 samples)
- proposal 47.234 (330 samples)
- scheduler 0.028 (330 samples)
- validation 0.366 (330 samples)
- verification 1.795 (330 samples)

- click median 95% bootstrap interval 28.015 to 34.321 ms
- text median 95% bootstrap interval 0.357 to 0.373 ms
- scroll median 95% bootstrap interval 0.355 to 0.379 ms
- navigation median 95% bootstrap interval 28.298 to 30.047 ms

## B synthetic overlap and repeated clicks

|Delay ms|Mode|Correct / total|Calls|Onset P50 / P95 ms|Intent P50 / P95 ms|
|---|---|---:|---:|---|---|
|50|sequential|15/15|15|220.797 / 234.088|158.552 / 159.805|
|50|optimized|15/15|10|173.578 / 221.642|111.836 / 158.788|
|150|sequential|15/15|15|314.676 / 331.968|252.079 / 269.211|
|150|optimized|15/15|10|267.877 / 301.952|205.393 / 239.059|
|300|sequential|15/15|15|472.86 / 484.916|409.651 / 412.538|
|300|optimized|15/15|10|411.332 / 458.857|349.173 / 396.596|
|600|sequential|15/15|15|770.595 / 785.479|709.136 / 711.754|
|600|optimized|15/15|10|718.096 / 772.579|656.327 / 710.526|
|1000|sequential|15/15|15|1170.517 / 1180.482|1106.873 / 1110.861|
|1000|optimized|15/15|10|1117.371 / 1169.596|1055.322 / 1108.296|
