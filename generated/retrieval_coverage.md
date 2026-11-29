# Retrieval Coverage

What experimental sectioned retrieval indexes for each active guideline, from the record sections published in dist/retrieval_manifest.json. Sizes are characters of authored text behind each section, before the heading is added. Token counts, and the check that no input is truncated, belong to the retrieval builder, because they depend on the embedding model's tokenizer.

| Guideline | criterion | rationale | review_prompts | example_defect | example_acceptable | distinction | tool_guidance | Profiles | Passes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CL.1 | 153 | 173 | 273 | 156 | 67 | 0 | 488 | claim_review, challenge_review | claim_review/wording |
| CL.2 | 162 | 131 | 194 | 186 | 104 | 0 | 603 | claim_review | claim_review/wording |
| CL.3 | 287 | 255 | 346 | 372 | 425 | 0 | 1008 | claim_review | claim_review/wording |
| CL.4 | 197 | 183 | 132 | 232 | 109 | 2 × 388 | 628 | claim_review, challenge_review | claim_review/wording |
| CL.5 | 253 | 173 | 366 | 162 | 111 | 1 × 168 | 712 | claim_review, context_review | claim_review/wording |
| CL.6 | 292 | 87 | 174 | 213 | 161 | 0 | 422 | claim_review | claim_review/wording |
| AR.1 | 440 | 131 | 428 | 478 | 408 | 0 | 599 | claim_review, strategy_review, evidence_review, assumption_review, justification_review, context_review, challenge_review | claim_review/structure |
| AR.2 | 221 | 60 | 154 | 224 | 609 | 0 | 348 | strategy_review | - |
| AR.4 | 190 | 87 | 185 | 324 | 185 | 1 × 237 | 278 | claim_review | claim_review/structure |
| AR.5 | 183 | 100 | 258 | 400 | 426 | 0 | 370 | claim_review, context_review | claim_review/structure |
| AR.6 | 254 | 534 | 206 | 165 | 184 | 4 × 645 | 229 | claim_review, context_review | claim_review/structure |
| AR.7 | 395 | 429 | 482 | 267 | 229 | 1 × 127 | 542 | claim_review, assumption_review, context_review | claim_review/structure |
| AR.8 | 260 | 242 | 162 | 266 | 361 | 0 | 311 | justification_review | - |
| AR.9 | 265 | 177 | 234 | 312 | 231 | 0 | 286 | justification_review | - |
| EV.1 | 203 | 80 | 206 | 251 | 211 | 0 | 384 | claim_review, evidence_review | claim_review/structure |
| EV.2 | 281 | 340 | 344 | 229 | 283 | 0 | 451 | evidence_review | - |
| EV.3 | 216 | 105 | 181 | 217 | 74 | 0 | 464 | claim_review | claim_review/structure |
| EV.4 | 190 | 115 | 152 | 186 | 70 | 0 | 418 | evidence_review | - |
| EV.5 | 188 | 483 | 336 | 245 | 349 | 1 × 230 | 410 | evidence_review, justification_review | - |
| EV.6 | 326 | 129 | 239 | 274 | 377 | 0 | 233 | evidence_review | - |
| EV.7 | 425 | 194 | 357 | 210 | 134 | 0 | 547 | evidence_review | - |
| EV.8 | 258 | 261 | 306 | 206 | 166 | 0 | 484 | evidence_review | - |
| EV.9 | 352 | 403 | 412 | 336 | 300 | 0 | 346 | claim_review, strategy_review | claim_review/structure |
| SU.1 | 323 | 305 | 373 | 402 | 447 | 2 × 432 | 271 | claim_review, strategy_review, evidence_review | claim_review/sufficiency |
| SU.2 | 449 | 443 | 328 | 321 | 333 | 1 × 162 | 571 | claim_review, strategy_review, assumption_review | claim_review/sufficiency |
| SU.3 | 260 | 117 | 239 | 264 | 482 | 0 | 492 | evidence_review, justification_review | - |
| SU.4 | 407 | 390 | 337 | 506 | 351 | 1 × 217 | 784 | claim_review, assumption_review | claim_review/sufficiency |
| SU.5 | 307 | 214 | 314 | 329 | 815 | 0 | 488 | claim_review, justification_review | claim_review/sufficiency |
| SU.6 | 363 | 330 | 437 | 499 | 410 | 0 | 502 | claim_review, evidence_review | claim_review/sufficiency |
| SU.7 | 241 | 122 | 259 | 418 | 446 | 0 | 318 | evidence_review, justification_review | - |
| SU.8 | 228 | 212 | 359 | 426 | 347 | 0 | 257 | claim_review, evidence_review | claim_review/sufficiency |
| SU.10 | 223 | 225 | 276 | 346 | 571 | 0 | 508 | assumption_review | - |
| SU.11 | 541 | 262 | 318 | 425 | 836 | 1 × 202 | 315 | claim_review, challenge_review | claim_review/sufficiency |
| LF.1 | 159 | 83 | 130 | 186 | 185 | 0 | 205 | claim_review, strategy_review | claim_review/reasoning |
| LF.2 | 186 | 151 | 198 | 312 | 303 | 0 | 244 | claim_review, evidence_review | claim_review/reasoning |
| LF.3 | 169 | 195 | 208 | 323 | 345 | 0 | 510 | claim_review, justification_review | claim_review/reasoning |
| LF.4 | 272 | 254 | 276 | 364 | 431 | 0 | 519 | claim_review, justification_review | claim_review/reasoning |
| LF.5 | 195 | 75 | 299 | 413 | 628 | 3 × 590 | 268 | claim_review, evidence_review | claim_review/reasoning |
| LF.6 | 180 | 182 | 309 | 268 | 661 | 0 | 596 | claim_review | claim_review/reasoning |
| LF.7 | 420 | 439 | 362 | 435 | 615 | 3 × 528 | 765 | claim_review, evidence_review | claim_review/reasoning |
| RD.1 | 202 | 178 | 207 | 228 | 273 | 0 | 423 | claim_review, evidence_review, assumption_review, justification_review, context_review | claim_review/reasoning |
| RD.2 | 192 | 346 | 175 | 121 | 228 | 1 × 203 | 464 | claim_review | claim_review/wording |
| RD.3 | 384 | 461 | 359 | 365 | 340 | 2 × 319 | 665 | claim_review, context_review | claim_review/sufficiency |
| RD.4 | 150 | 143 | 219 | 257 | 94 | 0 | 436 | claim_review | claim_review/wording |
| RD.5 | 184 | 145 | 149 | 199 | 106 | 0 | 436 | claim_review, justification_review | claim_review/wording |

## Sections without text

No missing sections.

## Guidelines outside every review profile

No unscoped guidelines.
