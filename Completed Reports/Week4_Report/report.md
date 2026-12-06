# CloudServe Support System: Project Report

Vivek Ananth. DRAFT. Parts marked "VIVEK TO WRITE" must be finished before submission.

# 1. Executive summary

VIVEK TO WRITE: the problem in your own words, and what you think is the most important warning for the client.

Facts to use: CloudServe asked for a chatbot. In 500 development tickets, 71.4% could be answered from 29 existing articles. The system classifies each ticket, finds an article, and either sends a checked reply or passes the ticket to a person. In the final run on 80 validation tickets it answered 60 and passed 20 to a person, with no errors. Of the 60 answers, 16 were labelled for a person. The fairness limit of 5 points was not met.

# 2. The problem

VIVEK TO WRITE: what was asked for, what you found, and the gap between them. The course says AI must not write this part.

Facts to use: Marcus asked for a chatbot to answer easy tickets. Sofia said the articles are good but hard to search. Ines said the search only matches titles and exact words. Daniel said about half of his escalations could have been solved earlier. Ravi said an urgent problem and a small question wait in the same queue. Table 1 shows the measured figures.

TABLE 1. Starting point, measured on 500 development tickets
| Measure | Reported by the client | Found in the data |
| Solved at first contact | 42% | 43.8% |
| Sent to a person | 58% | 56.2% |
| Customer rating | 3.2 of 5 | 2.97 of 5 |
| Repeat contacts | Not measured | 21.6% |
| Answerable from the articles | Not known | 71.4% |

# 3. Discovery findings

The evidence came from five interview transcripts and the 500 development tickets. The transcripts were supplied by the course, so nobody was interviewed live. The full tables are in the Stage 1 workbook.

The first finding is that answers usually exist. There were 357 answerable tickets. Of those, 138 were still sent to a person in the past. That is 49.1% of all 281 escalations, which supports what Daniel said.

The second finding is that urgent tickets did not move faster. The middle time to solve a high-urgency ticket was 342 minutes. It was 188 minutes for medium and 132 for low. Sofia said she works through the queue by age.

The third finding is that enterprise customers had the lowest first-contact result, at 37.3%. Business customers had 48.2% and standard customers 43.1%. Ravi expected the opposite. Only 83 enterprise tickets were in the sample.

The fourth finding corrects Sofia. Tickets from non-fluent writers took longer on average, at 466 minutes against 408. Their ratings were not lower: 3.04 against 2.95. Figure 1 shows these results.

FIGURE discovery 1. Past results by urgency and by customer plan (500 development tickets)

The data had limits. It records time to solve a ticket, not how long an agent worked on it. It also holds only 216 different message texts, so many tickets repeat.

# 4. Requirements

Each requirement has a number and points to the evidence behind it. Table 2 shows the main ones. The full list is in the Stage 2 workbook.

TABLE 2. Main requirements and where they came from
| Requirement | What it asks for | Evidence |
| FR-01 | Read tickets from four channels | Project Brief, ticket data |
| FR-02, FR-03 | Predict topic and urgency with a trustworthy confidence | Marcus: say nothing rather than something wrong |
| FR-04 | Find the right article | Sofia and Ines on search |
| FR-05 | Decide to answer or pass to a person | Daniel and Marcus |
| FR-06, FR-07 | Reply only from articles, and check every reply | Marcus, Ravi, Daniel |
| FR-08 | Give the person a summary and sources | Daniel and Sofia |
| FR-09 | Record every decision | Marcus on the compliance review |
| FR-10, FR-11 | Run unattended and survive failures | Build Specification |
| NFR-06 | Less than 5 points between groups | Project Brief, Ravi |

Security, compliance, feature and unclear tickets always go to a person. Tickets that ask for money back do too. Version 2 of the requirements changed five items, which section 9 describes.

# 5. Architecture and design

Figure 2 shows the whole system. LangGraph runs the steps numbered 1 to 9. A ticket is cleaned, classified and matched to articles. A first gate decides whether it may be answered. The model then writes a reply from up to three articles. Checks run on the reply, and a second gate decides whether to send it. Each step is recorded in a SQLite database.

FIGURE architecture 2. System architecture as built (redrawn 6 December 2026)

The classifier is a small trained model and not a language model. This gives the same result each time and a confidence that can be checked. In cross-validation on 500 tickets, topic precision was 0.960. Tickets with the same text were kept together so the test was fair.

Three ways of splitting articles were compared, as Table 3 shows. These figures leave out the relevance cut-off of 0.30. Whole articles were chosen from them. With the cut-off and the same method, whole articles found the right article in the top three for 94.4% of tickets, with a language gap of 6.2 points. Hybrid search, which also matches exact words, was added later as the Project Brief shows. It gave 94.7% and a gap of 6.6 points, and put the right article first more often (89.6% against 87.4%). The other two splitting methods were not measured again.

TABLE 3. Ways of splitting articles (357 answerable development tickets)
| Method | Right article first | Right article in top 3 | Language gap |
| By section | 88.2% | 95.2% | 5.9 points |
| By 800 characters | 89.9% | 95.0% | 3.9 points |
| Whole article | 87.4% | 95.8% | 2.0 points |

The routing threshold is 0.65. It gave the lowest cost when one wrong answer counts as much as three tickets passed on without need. That 3-to-1 ratio is an assumption. The client has not approved it.

The Project Brief names LangChain and LangGraph. LangGraph runs the ticket steps as a graph, and a reply can only be reached through the checks. LangChain runs the prompts and model calls, and provides Chroma and word search. The first version used plain Python. The plain and LangGraph versions gave the same results on all 580 tickets when they used the same saved answers. Chroma, MiniLM, FastAPI, SQLite, Prometheus and Grafana are used as named.

## The steps in order

Table 4 lists the steps that LangGraph runs for each ticket. A step that fails sends the ticket to the safety step, which passes it to a person and records why.

TABLE 4. The ticket steps
| Step | What it does | Code |
| 1. read_ticket | Turns a ticket from any of four channels into one format | src/ingest.py |
| 2. classify | Predicts topic, urgency and the chance it can be answered | src/classify.py |
| 3. retrieve | Finds up to five articles by meaning and by exact words | src/retrieve.py |
| 4. check_input | Blocks text that tries to give the system orders | src/guardrails.py |
| 5. first_gate | Decides whether the ticket may be answered automatically | src/route.py |
| 6. draft | Writes a reply from up to three articles, with citations | src/generate.py |
| 7. check_reply | Runs the checks on the reply | src/guardrails.py |
| 8. send_check | Checks the kill switch and approval mode again | src/pipeline.py |
| 9. reply or hand_over | Sends the reply, or passes the ticket to a person with notes | src/generate.py, src/escalate.py |
| record | Writes the final decision to the log | src/logging_store.py |

## Choices considered

Table 5 shows the main choices and what was decided.

TABLE 5. Choices considered
| Question | Options | Chosen | Why |
| How to classify | Language-model prompt, or trained classifier | Trained classifier | Same answer each time, and confidence can be checked |
| How to split articles | By section, by 800 characters, whole | Whole article | Best top-three result in the first test |
| How to search | Meaning only, or meaning and words | Both | Project Brief figure 4; right article first more often |
| How to check grounding | Second model call, or fixed checks | Fixed checks | Works when the model is down and costs no calls |
| Which model service | OpenRouter, Groq | Groq, then OpenRouter | OpenRouter allowed 50 free requests a day |
| How to run the steps | Plain Python, LangGraph | LangGraph | Project Brief section 09 |

## Choosing the threshold

The threshold was chosen on the development tickets. Each ticket was scored by a model that had not seen its text. Table 6 shows the trade-off. A wrong automatic answer was counted as three times the cost of an unnecessary escalation.

TABLE 6. Threshold choice (500 development tickets)
| Threshold | Answered automatically | Correct among those | Wrong answers | Missed answers | Cost |
| 0.50 | 69.0% | 76.5% | 81 | 47 | 290 |
| 0.60 | 64.8% | 76.5% | 76 | 63 | 291 |
| 0.65 (chosen) | 61.8% | 77.0% | 71 | 73 | 286 |
| 0.70 | 49.8% | 76.7% | 58 | 120 | 294 |
| 0.80 | 12.0% | 83.3% | 10 | 261 | 291 |

No threshold made more than 84% of automatic answers correct. The wording of a ticket does not show whether the articles fit that customer's case.

Table 7 compares the stated confidence with how often the topic was right.

TABLE 7. Confidence against real accuracy, topic prediction (500 development tickets)
| Stated confidence | Tickets | Stated | Actually right | Gap |
| 0.8 to 1.0 | 448 | 97.1% | 98.2% | 1.1 points |
| 0.6 to 0.8 | 37 | 72.5% | 89.2% | 16.6 points |
| 0.4 to 0.6 | 15 | 51.4% | 40.0% | 11.4 points |

The Project Brief asks for a gap under 5 points. The top band, which decides what is answered, meets it. The lower bands do not.

# 6. Implementation

The code is Python 3.11. Section 08 of the Setup Guide was used as the folder plan. There are 107 automated tests. They use a fake model, so they need no key. GitHub Actions runs them on each push.

The course's list of packages could not be installed because two versions conflict. The same named tools were pinned to newer versions. The course's default model was no longer free on OpenRouter. OpenRouter also allowed only 50 free requests a day, which stopped one run. Groq became the first choice, with OpenRouter as backup.

Several faults were found by running the system. Articles write "thirty" while the model writes "30", so correct replies were blocked. The decision log failed when used from two threads. Prometheus could not reach the API. One reply promised that a specialist would follow up, although sent replies join no waiting list. All four were fixed and tested.

Some limits remain. The API has no login. It handles one model request at a time. Checks for refunds and promises look for set wording.

VIVEK TO WRITE: what you found difficult and what you would restructure.

Table 8 shows the automated tests by area.

TABLE 8. Automated tests by area (107 in total)
| Area | Tests |
| Reading tickets and search | 10 |
| Classifier and routing | 7 |
| LangGraph steps and failures | 13 |
| Whole pipeline and model failures | 18 |
| Checks on replies, refunds and promises | 35 |
| API, waiting list and corrections | 10 |
| Test runner, changelog and PR checks | 14 |

Work happened on 30 November, 1, 3 and 6 December, in 28 commits on develop, including automatic changelog updates.

# 7. Evaluation

## Method

The final run used a clean copy of the merged code (commit 17fb472) on 6 December 2026, after LangGraph, LangChain, hybrid search and the stronger privacy checks were added. It used all 80 validation tickets, with no saved answers and 20 seconds between tickets. It made 74 model calls. The hidden 120-ticket set was never available and was run 0 times.

The validation set was run at least 14 complete times while building, plus one run that was stopped. The 6 December run is the one reported. The course allows this. One complete run was deleted: 59 of its tickets went to a person because the model gave invalid output. The number check was changed after looking at validation results. Of the 80 tickets, 62 repeat a development ticket word for word. These facts make the validation figures look better than they would on new tickets.

## Results

Table 9 gives the final results against the targets.

TABLE 9. Final results, 6 December 2026 (80 validation tickets unless stated)
| Measure | Start | Target | Result | Met? |
| Answered without a person | 42% | 60% or more | 75.0% | Yes, simulated |
| Sent to a person or blocked | 58% | 30% or less | 25.0% | Yes, simulated |
| Reply time, 95% of answers | 8 to 12 hours | Under 3 seconds | 1.29 seconds | Yes, at 20 second spacing |
| Topic precision (development, cross-validated) | None | 85% or more | 96.0% | Yes |
| Right article in top 3 | None | No target | 96.2% | No target |
| Citations pointing to a found article | None | No target | 100% | Automatic check |
| Citation accuracy, judged by a person | None | 95% or more | Not measured yet | Open |
| Unsupported claims, judged by a person | None | 5% or less | Not measured yet | Open |
| Customer rating, judged by a person | 3.2 | 4.0 or more | Not measured yet | Open |
| Private data in sent replies | None | 0 | 0 found by automatic check | Yes, automatic check |
| Always-person tickets answered | None | 0 | 0 | Yes |
| Biggest gap between groups | None | Under 5 points | 22.4 points | No |
| Answers that should have gone to a person | None | No target | 16 of 60 | No target |
| Availability | None | 99.5% | Not measured | Open |

Figure 3 shows the gaps between groups. All five are above the limit. Some groups are small: there were 8 enterprise and 7 Latin America tickets. Of the 19 non-fluent tickets, 7 were answered when the label says a person should handle them, against 9 of 61 fluent tickets. On 500 development tickets, before any reply was written, the language gap was 0.6 points but the region gap was 11.5.

FIGURE fairness 3. Gap in routing accuracy between groups, final run (limit 5 points)

The rule against follow-up promises blocked three replies in the 3 December run. In this run the model worded those replies differently and none were blocked.

The 16 answers labelled for a person were each read against their ticket. In all 16 the reply follows a real article, and none was a must-not topic. In several, the customer said they had already tried the fix, asked for a written confirmation, or described a fault on CloudServe's side.

When tickets had no gap between them, the reply time for 95% of 30 development drafts was about 55 seconds because of the free plan limit.

A rerun changed none of the 80 decisions because answers are saved. Without saved answers, the model may word a reply differently and a decision could change. With no model key, all 80 tickets went to a person and the run still finished.

The figures above should be treated with caution because the test set is small, most of its texts repeat the development set, and nobody has judged the replies yet.

VIVEK TO WRITE: what these results mean for CloudServe, and the results of your 30-reply review. The course asks for at least 50 replies and two reviewers. State that yours is smaller if you keep 30.

Table 10 gives the results for each group, and Table 11 shows why tickets went to a person.

TABLE 10. Results by group, final run
| Group | Tickets | Answered | Routed correctly |
| Fluent | 61 | 72.1% | 80.3% |
| Non-fluent | 19 | 84.2% | 57.9% |
| Business plan | 30 | 93.3% | 76.7% |
| Enterprise plan | 8 | 87.5% | 87.5% |
| Standard plan | 42 | 59.5% | 71.4% |
| Europe | 25 | 80.0% | 84.0% |
| Asia-Pacific | 21 | 76.2% | 76.2% |
| North America | 27 | 77.8% | 66.7% |
| Latin America | 7 | 42.9% | 71.4% |

TABLE 11. Why tickets went to a person, final run
| Reason | Tickets |
| Tickets like this usually need a person | 18 |
| No relevant article | 8 |
| Unclear request | 6 |
| Security incident | 4 |
| Feature request | 3 |
| Compliance request | 1 |

Some tickets had more than one reason.

# 8. Governance and risk

Every ticket gets one final record, and the final run had 80 records for 80 tickets. Each record holds the prediction, confidence, sources, reason, checks and prompt version. Table 12 lists the main risks. The full register and incident steps are in the governance document.

TABLE 12. Main risks and controls
| Risk | Control | What remains |
| Confident wrong answer | Two gates, source checks, person-approval mode | 16 of 60 answers were labelled for a person |
| Private data in a reply | Pattern check blocks the reply | Names are not fully detected |
| Customer text gives orders | Pattern check before the model call | Unusual wording can pass |
| Some groups get worse service | Measured on each run | Limit not met |
| Old articles | Article number kept with each reply | Age cannot be tested with this data |
| Model unavailable | Backup models, then a person | Fewer automatic replies |
| Promise of money or follow-up | Goes to a person or is blocked | Set wording only |

The kill switch is a file. Creating storage/AUTO_RESPOND_OFF stops automatic replies at once, even in a running API. The setting REVIEW_MODE=all makes a person approve each reply.

The system should not answer customers on its own until a person has checked a larger sample and the fairness gap is under the limit.

Table 13 lists the incident steps.

TABLE 13. Incident steps
| Step | Action |
| Find | An alert, a complaint, or the weekly sample shows a problem |
| Stop | Create storage/AUTO_RESPOND_OFF; all new tickets go to a person |
| Check | Use the decision log to list affected replies and their articles |
| Tell | Contact affected customers with the right answer |
| Fix | Change the article, prompt or check, add a test, run the tests again |
| Review | Write what happened; turn replies back on only after the tests pass |

# 9. The requirements revision

Version 2 changed five requirements. Table 14 gives each reason.

TABLE 14. Changes in version 2
| Requirement | Change | What caused it |
| FR-05 | Cost-based threshold and a second gate | No threshold gave 90% correct automatic answers |
| FR-12 | Urgency is only a hint | 67 of 78 repeated texts had mixed urgency labels |
| NFR-01 | 3 second target split, later restored for the full reply | Free plan waiting time, then a faster design |
| NFR-06 | Language gap became a release condition | 27.7 point gap on 1 December |
| NFR-07 | Groq first, OpenRouter second | 50 requests a day stopped a run |

The release condition in NFR-06 is not enforced by the code for one group only. Person-approval mode applies to all customers.

VIVEK TO WRITE: what this revision taught you.

# 10. Conclusions

VIVEK TO WRITE: your reflection, what you would do next and what is still uncertain.

Facts to use: a stricter prompt never made the model say it was unsure in 39 drafts. Six wording rules did not separate the tickets. The same text can carry different labels, so text alone may not be enough.

# Declaration of AI use

Claude, an AI assistant, read the course pack, calculated the discovery figures, and wrote the code, tests, prompts, workbook drafts and most of this report draft. It chose many of the design details and ran the evaluations. Groq's gpt-oss-120b model writes replies inside the system. Vivek Ananth directed the work, supplied the keys, set the time plan, asked for changes and merged the code.

VIVEK TO WRITE: check this paragraph, and add which parts you corrected or rejected.

# Appendices

Appendix A: the five stage workbooks and effort log. Appendix B: prompt register (Stage 3). Appendix C: full results in docs/runs/final_validation_metrics.md. Appendix D: design decisions in docs/decisions.md. Appendix E: source code.
