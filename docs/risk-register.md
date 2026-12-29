# Risk register

Version 1.2, 28 December 2026. Owner of all risks: Roman Kutbeyev. Next review: sprint 5.

Impact is from 1 (small) to 5 (project fails). Score = probability x impact. Cost = extra hours x 2,500 KZT + extra cash. 2,500 KZT per hour is my planning assumption, not a salary. GPU price: 0.89 USD per hour (RunPod RTX 4090, December 2026), 456.73 KZT per USD (National Bank, 26 December 2026).

| ID | Risk | Type | P, % | Impact | Score | Hours | Cash, KZT | Cost, KZT | P x cost, KZT | Response | Trigger |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | The model works much worse on images from other cameras | Technical | 60 | 4 | 2.4 | 8 | 0 | 20,000 | 12,000 | Accept and report. Test on IDRiD, show the drop with intervals, limit the conclusions | External QWK is lower than internal by more than 0.10 |
| R2 | Weak results on rare grades 1, 3 and 4 | Technical | 60 | 3 | 1.8 | 8 | 0 | 20,000 | 12,000 | Reduce. Class weights from the train part only, recall for every grade | Recall of any grade is below 0.50 |
| R14 | The model uses the shape of the photo border as a hint (confirmed in the data on 26 Dec) | Technical | 90 | 4 | 3.6 | 8 | 0 | 20,000 | 18,000 | Reduce. Same round mask for all images (PB-29), compare heatmaps before and after | Heatmap peak is outside the retina in more than 10% of images |
| R3 | Same patient in different parts, results look too good | Technical | 40 | 4 | 1.6 | 6 | 0 | 15,000 | 6,000 | Reduce. Duplicate groups stay together, the limit is written in the report | New duplicates are found after the split |
| R4 | No access to IDRiD or Messidor-2 in time | External | 30 | 4 | 1.2 | 6 | 0 | 15,000 | 4,500 | Reduce. Ask for access in sprint 5, IDRiD first because its licence is open | No files by 24 Jan |
| R5 | I cannot explain some code written with AI help | Project | 40 | 5 | 2 | 10 | 0 | 25,000 | 10,000 | Avoid. Code walk-through without AI in sprint 4 (PB-09) | I cannot explain a module in my own words |
| R6 | A late or wrong upload to Moodle | Project | 15 | 5 | 0.8 | 8 | 0 | 20,000 | 3,000 | Avoid. Upload one day earlier, download the file back and open it | Less than 24 hours left and nothing uploaded |
| R7 | The medical adviser is not available | External | 50 | 3 | 1.5 | 4 | 0 | 10,000 | 5,000 | Accept. Mark user needs as assumptions, compare maps with published examples | No meeting date by 18 Jan |
| R8 | Users read the result as a diagnosis | Ethical | 20 | 5 | 1 | 4 | 0 | 10,000 | 2,000 | Reduce. Notice on every screen, no treatment advice | A pilot user calls the output a diagnosis |
| R9 | Training on the Mac is too slow, a GPU must be rented | Financial | 25 | 3 | 0.8 | 4 | 8,130 | 18,130 | 4,533 | Reduce. Small model and image cache, at most 20 hours of rent | One training run takes more than 12 hours |
| R10 | A rented GPU is left running for a weekend | Financial | 10 | 3 | 0.3 | 0 | 24,389 | 24,389 | 2,439 | Avoid. Prepaid balance only, auto-stop, check the console every evening | Balance falls when no training runs |
| R11 | The tenge falls by 20% before the GPU is paid for | Financial | 20 | 1 | 0.2 | 0 | 1,626 | 1,626 | 325 | Accept. The amount is small | Rate above 548 KZT per USD |
| R12 | The laptop breaks | Financial | 5 | 5 | 0.3 | 16 | 150,000 | 190,000 | 9,500 | Transfer and reduce. Code on GitHub every day, weights in a second place, university PC as a reserve | Disk or battery errors |
| R15 | The scope grows and PA3 is not ready in time | Project | 40 | 4 | 1.6 | 10 | 0 | 25,000 | 10,000 | Reduce. Fixed order of items, optional parts are cut first (list in the sprint plan) | A sprint is more than 5 hours over the plan |
| R19 | A wrong number is read from a lab sheet and saved in the card | Technical | 30 | 4 | 1.2 | 6 | 0 | 15,000 | 4,500 | Reduce. Three readings must agree, limits for every test, blurred photos are refused, a person checks every number | Any wrong HbA1c in the test with real photos |
| R20 | Somebody in the same Wi-Fi reads patient data, because the connection has no encryption | Legal | 15 | 4 | 0.6 | 8 | 0 | 20,000 | 3,000 | Avoid. Phones are off by default, own hotspot, invented patients only. HTTPS is needed before any real use | Any plan to use real patients |
| R21 | The lab sheet reader works only on macOS, so the Docker image will not have it | Technical | 90 | 2 | 1.8 | 4 | 0 | 10,000 | 9,000 | Accept. The numbers can be typed by hand. Another reader only if time remains (PB-41) | Always present until there is another reader |
| R16 | Patient cards get into Git or to other people | Legal | 10 | 5 | 0.5 | 8 | 0 | 20,000 | 2,000 | Avoid. Invented patients, codes instead of names, database outside Git, access only with a one-time code | Any real name or patient file outside the local database |
| R17 | The risk model does not fit people in Kazakhstan, because the data is from the USA | Technical | 60 | 3 | 1.8 | 4 | 0 | 10,000 | 6,000 | Accept and report. The result is only a reason for a blood test | Always present until there is local data |
| R18 | The supervisor does not accept the diabetes module | Project | 15 | 4 | 0.6 | 6 | 0 | 15,000 | 2,250 | Reduce. Ask in sprint 4. The check of one photo works without the patient part | No answer by 3 Jan |
| R13 | Dataset rules are broken or a key gets into Git | Legal | 5 | 5 | 0.3 | 8 | 0 | 20,000 | 1,000 | Avoid. .gitignore for data and weights, check of every commit | Any image, weight file or token in git status |

Sum of P x cost: 127,047 KZT. This is the reserve for the course part of the project.
