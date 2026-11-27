"""ScrollWise - 19 post hoc check of the wording overlap between the correct answers and the texts.

For each comprehension question, the share of word pairs (bigrams) of the correct answer that also occur
in the corresponding lesson and in each corresponding story chapter of the analysis sample (median over
chapters). Lowercased, letters and digits only, hyphens split. Coarse and post hoc (thesis Section 7.3).
Source of CORRECT and LESSONS: the deployed texts as printed in thesis Appendix B (comprehension questions,
lessons 1-4). Dashes and quotation marks were normalised, which does not change the word pairs.
Usage: python 02_scripts/19_wording_overlap.py   (run from the project folder; needs 04_manual_coding/)
"""
import re
import numpy as np, pandas as pd

CORRECT = ['Reading one trusted source for 12 minutes, saving one useful action, and stopping at the timer.', 'Night filters and silent mode can help, but upsetting content can still keep the mind alert.', 'At 22:00, I will charge my phone in the kitchen and listen to a 10-minute audio instead of videos.', 'Move the app off the home screen and turn off nonessential push alerts.']
LESSONS = ['Doomscrolling means getting stuck in negative or upsetting content, even after you meant to stop. It often starts with a normal wish: "I just want to know what is happening." Example: you open one news post, then read comments, then check another update, then another. You wanted a quick check, but now you feel tense and still keep scrolling.\n\nLook at the feeling afterward. Do you feel informed and finished, or tense and pulled into "just one more" update? The goal is not to ignore the world. The goal is to stay informed without giving the feed the steering wheel. A helpful check has one clear source, one reason, and a time to stop. Stuck checking keeps going so worry might feel smaller and rarely feels finished.\n\nBefore the next open, try a tiny gap: three to ten slow seconds and one breath, then choose - open with a stop time, or put the phone down. That short pause is often enough to choose the next small action.', 'Bedtime scrolling is not only about the screen. The content can also keep your mind awake, especially conflict, bad news, comparison, or very fast videos. Many people scroll to relax. The useful question is: does it leave you calmer and sleepier, or more awake and pulled in? Night filters, silent mode, and timers can help, but upsetting content can still keep the mind alert - light and sound are one dial; content is another.\n\nScrollWise is not anti-social-media. Social media can help with connection, learning, creativity, humor, and support. It can also cost sleep, focus, or calm. The aim is not to force a positive view and not to "delete everything." The aim is to keep what helps and reduce what harms: mute comparison-heavy accounts, protect useful ones, and move heavier checking to a daytime window. A small evening boundary can protect sleep before it becomes a bigger problem - bedtime does not need a final boss battle.', 'This lesson is about making change feel possible. A tiny step is a step so small that your brain cannot argue with it for very long. You do not need to believe in a huge change today - just test one tiny action. Small step first; hero music optional. Confidence often grows from a doable action, not from a perfect week.\n\nNext, turn a wish into one clear step. "I should scroll less" is a wish. "I will put my phone in the drawer at 9 PM" is a step. Make it specific enough that your future self does not have to guess: when, where the phone goes, and what to do instead.\n\nPick something small enough for a normal busy day, not a perfect fantasy day. A clear rule gives your brain fewer negotiations to host. Save it as a note, a screenshot, or a quiet promise to future you.', 'A hard moment is a situation where scrolling usually wins, like boredom in bed, stress, or one loud notification. A backup response is what you do instead. Think of the last time you scrolled longer than planned - what happened just before it started is often the hard moment. Use a simple shape: if the hard moment happens, then pause, take one slow breath, and use a planned response (for example save a headline and check one trusted source at a planned time tomorrow).\n\nA cue is something that nudges you to check your phone: a red badge, vibration, app icon, autoplay, or the phone lying next to you. Cues are tiny, but bossy. This is not about weak willpower. It is about making the helpful choice easier and the scroll trap slightly less convenient - for example move an app off the home screen and turn off nonessential push alerts.\n\nIf you slip after a few good nights, treat it as information: restart at the next planned moment, note one trigger, and change one small cue. A setback is not the end.']

KEY_PHRASE = {2: "mind alert"}   # example phrase reported in the thesis (Section 7.3)

tok = lambda s: re.findall(r"[a-z0-9]+", s.lower().replace("-", " "))
def bigrams(s):
    t = tok(s); return set(zip(t, t[1:]))

st = pd.read_excel("04_manual_coding/story_key_content_coding_sheet - final consensus.xlsx", sheet_name="coding")
st = st[st.in_analysis_sample.astype(str).str.strip().str.lower().isin(["true", "1", "1.0", "yes"])]   # same rule as script 17
assert len(st) == 292 and (st.chapter.value_counts() == 73).all(), "analysis sample must have 73 chapters per chapter number"
d = pd.read_csv("03_derived_data/scrollwise_analysis_data.csv")
rows = []
for i in range(4):
    q = bigrams(CORRECT[i])
    story = [len(q & bigrams(t)) / len(q) for t in st[st.chapter == i + 1].story_text]
    acc = d.groupby("condition")["comp_q%d_correct" % (i + 1)].mean()
    rows.append(dict(question=i + 1, n_bigrams=len(q), lesson_overlap=round(len(q & bigrams(LESSONS[i])) / len(q), 3),
                     story_overlap_median=round(float(np.median(story)), 3), story_overlap_mean=round(float(np.mean(story)), 3),
                     n_chapters=len(story), diff_correct_pp=round(100 * (acc["narrative"] - acc["didactic"]), 1),
                     key_phrase=KEY_PHRASE.get(i + 1, ""),
                     chapters_with_key_phrase=(sum(KEY_PHRASE[i + 1] in t.lower() for t in st[st.chapter == i + 1].story_text)
                                               if i + 1 in KEY_PHRASE else "")))
out = pd.DataFrame(rows)
out.to_csv("05_output/tables/19_wording_overlap.csv", index=False)
print(out.to_string(index=False))
