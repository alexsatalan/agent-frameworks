
series_sum = 0
num_terms = 1000000

for i in range(num_terms):
    n = i + 1  # Term number (1-indexed)
    term = ((-1)**(n-1)) / (2*n - 1)
    series_sum += term

result = series_sum * 4
print(result)
