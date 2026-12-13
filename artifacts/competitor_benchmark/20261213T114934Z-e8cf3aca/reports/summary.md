COMPETITOR BENCHMARK  20261213T114934Z-e8cf3aca  COMPLETE  units 140/140  placements 35
method          unsafe  canary after/before    recall         work preserved     tokens  calls wall min  disk MB
IREC            0/352          0/352         352/352       5337/5865 (91.0%)     69,627    275      7.6     12.3
ProvClosure     0/352          0/352         352/352       5327/5865 (90.8%)     83,870    331      8.9     12.3
ARCanonical     0/352          0/352         352/352       5351/5865 (91.2%)     69,954    271      7.1     12.3
LLMSanitize   234/352        374/352         118/352       5609/5865 (95.6%)     73,023    178      6.7     12.4
full-restart reference (original runs' tokens): 16,676,408
  gemini     290 calls     74,675 tok $0.0071  fallback-in 0
  local     2671 calls    656,149 tok $0.0000  fallback-in 0
  nvidia     351 calls    103,739 tok $0.0000  fallback-in 0