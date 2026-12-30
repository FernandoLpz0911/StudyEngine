# Design notes

How StudyEngine works and why some parts look the way they do.

## One answer, start to finish

`engine/scheduler/policy.py` picks a concept. `engine/service.py` builds the question, either from a generator in `engine/subjects/` or from a recall card. After the answer is graded, the FSRS state is updated and the answer is logged with its seed and parameters, so any question can be rebuilt. The CLI and the web app both go through `engine/loop.py`.

Everything is stored in one SQLite file, `data/app.db`.

## Problems and cards

Differential equations and probability have answers that can be computed, so those subjects use generators. A generator writes the question, the answer and the worked solution together, from the same numbers. Topics without a single computed answer, like proof techniques, use multiple choice cards.

Generated problems are always free response. An early version showed four options, and it was too easy to work backwards from them.

## Teaching before testing

At first the app only asked questions. Some Exam P topics had 18 attempts and still weren't sticking. Now a topic starts with a worked solution, then a similar solved problem, and then nothing. It moves up when accuracy is high enough and goes back after several misses in a row.

Only answers without help count toward readiness. Guided work is shown as a separate number.

## New topics and exam dates

Reviews used to come before anything new, so on busy days no new topics were ever opened. When a subject has an exam date, the remaining topics are now spread over the days left. New ones pause when accuracy is low, unless the exam is close.

Topics that unlock the most other topics come first. In the last month the app aims for higher retention, and it never schedules a review after the exam.

## Projected score

Readiness is shown as the score you would get today: accuracy times current retention for each topic, weighted by how much it counts on the exam. Topics you haven't studied count as a one in five guess.

## Mock exams

A mock exam has the real number of questions, options and minutes, and its topics follow the syllabus weights. The server keeps the clock and the answers, so a refresh loses nothing, and the right answers are not sent to the page until the exam is over.

The wrong options come from known wrong methods where there are some. The place of the right answer is picked first. An early version put the other options evenly around it, and the middle one was right 39% of the time.

A mock exam does not change the projected score. It is there to check it, so the result shows the two side by side. Topics you missed come back in the next study session.

## Study gate

On Linux with X11, `python -m engine.cli.gate` can block the desktop until the day's correct answers are done. It runs without root, and it always lets go if something breaks. It doesn't work on Wayland.
