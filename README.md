# University Helpdesk Bot

A small desktop chatbot that answers common university questions: CGPA, fees, office hours, deadlines and admission. It runs fully offline. There is no API and no internet connection involved, and the answers come from a CSV file.

I built it as a project for my AI course.

## How it works

Each row of `helpdesk_bot/data/helpdesk_data.csv` holds a category, a question, some keywords and an answer. When you type something, the bot:

1. lowercases the text, drops stopwords, maps synonyms to one word ("gpa" becomes "cgpa", "deadline" becomes "due") and stems the rest;
2. turns the question and every CSV row into TF-IDF vectors;
3. picks the row with the highest cosine similarity;
4. replies with "Sorry, I can't answer that question at this moment." if the best score is under 0.20, or if the question contains a topic word that the matched row never mentions.

Greetings like "hello" get their own short reply.

## Run it

You need Python 3.8 or newer. Tkinter comes with the standard Windows and macOS installers. On Ubuntu or Debian, install it with `sudo apt install python3-tk`.

```
git clone https://github.com/<your-username>/university-helpdesk-bot.git
cd university-helpdesk-bot
python -m helpdesk_bot
```

No `pip install` is needed.

## Project layout

```
helpdesk_bot/
    engine.py              answer engine (no GUI code)
    gui.py                 Tkinter chat window
    __main__.py            entry point for python -m helpdesk_bot
    data/helpdesk_data.csv knowledge base
tests/
    test_engine.py
```

## Tests

```
python -m unittest discover -s tests -t .
```

The tests only cover the engine, so they run without a display.

## Changing the answers

Open `helpdesk_bot/data/helpdesk_data.csv` and edit or add rows. Keep the four columns (`category,question,keywords,answer`) and wrap any answer that contains a comma in double quotes. New categories show up in the sidebar by themselves. The dates and fees in the file are sample values, so replace them with your own university's.

## Limits

It matches words, not meaning. A question phrased in a way the keywords don't cover can get the "can't answer" reply even when the answer is in the file. Adding more keywords to a row is the usual fix.

## License

MIT. See `LICENSE`.
