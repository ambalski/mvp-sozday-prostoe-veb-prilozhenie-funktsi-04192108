import os
from flask import Flask, request, render_template_string
import re
from collections import Counter

app = Flask(__name__)

HTML_PAGE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8" />
    <title>Анализатор диалогов</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 2em;
            background: #f9f9f9;
            color: #333;
        }
        h1 {
            color: #2c3e50;
        }
        .upload-zone {
            border: 2px dashed #3498db;
            padding: 2em;
            text-align: center;
            background: #ecf0f1;
            cursor: pointer;
            margin-bottom: 1em;
            transition: background 0.3s ease;
        }
        .upload-zone:hover {
            background: #d6eaf8;
        }
        input[type="file"] {
            display: none;
        }
        .results {
            background: white;
            padding: 1em 2em;
            border-radius: 8px;
            box-shadow: 0 0 10px #ccc;
            margin-top: 2em;
        }
        .section {
            margin-bottom: 1.5em;
        }
        .section h2 {
            border-bottom: 2px solid #3498db;
            padding-bottom: 0.3em;
            margin-bottom: 0.5em;
            color: #2980b9;
        }
        ul {
            list-style: disc inside;
            padding-left: 0;
        }
        .summary {
            font-style: italic;
            background: #dff0d8;
            padding: 1em;
            border-radius: 5px;
            border: 1px solid #d0e9c6;
        }
        button {
            background: #3498db;
            color: white;
            border: none;
            padding: 0.7em 1.5em;
            font-size: 1em;
            border-radius: 5px;
            cursor: pointer;
            margin-top: 0.5em;
        }
        button:hover {
            background: #2980b9;
        }
    </style>
</head>
<body>
    <h1>Анализатор диалогов</h1>
    <form method="POST" enctype="multipart/form-data">
        <label class="upload-zone" for="fileinput">Загрузите ваш диалог здесь (txt-файл)</label>
        <input type="file" id="fileinput" name="file" accept=".txt" required />
        <br />
        <button type="submit">Проанализировать</button>
    </form>

    {% if error %}
        <p style="color:red;">{{ error }}</p>
    {% endif %}

    {% if participants %}
    <div class="results">
        <div class="section">
            <h2>Участники разговора</h2>
            <ul>
                {% for p in participants %}
                <li>{{ p }}</li>
                {% endfor %}
            </ul>
        </div>
        <div class="section">
            <h2>Ключевые инсайты</h2>
            {% if insights %}
                <ul>
                {% for insight in insights %}
                    <li>{{ insight }}</li>
                {% endfor %}
                </ul>
            {% else %}
                <p>Инсайты не найдены.</p>
            {% endif %}
        </div>
        <div class="section">
            <h2>Краткое резюме</h2>
            <p class="summary">{{ summary }}</p>
        </div>
    </div>
    {% endif %}
</body>
</html>
"""

KEYWORDS = [
    "важно", "согласен", "проблема", "решение", "нужно", "предложение",
    "обсудить", "задача", "вопрос", "ответ", "проект", "срок", "договорились",
    "итог", "результат", "ошибка", "тест", "план", "следующий шаг", "дальше",
    "обязательно", "сделать", "помощь", "поддержка"
]

def parse_dialog(text):
    # Определяем участников по шаблону "Имя: реплика"
    pattern = re.compile(r"^([\wА-Яа-яЁё\-]+):", re.MULTILINE)
    participants = set(pattern.findall(text))

    # Собираем все реплики для анализа
    lines = text.splitlines()
    all_text = []
    for line in lines:
        # Убираем имя участника и двоеточие
        m = re.match(r"^[\wА-Яа-яЁё\-]+:\s*(.*)", line)
        if m:
            all_text.append(m.group(1).lower())
        else:
            all_text.append(line.lower())

    full_text = " ".join(all_text)

    # Частотный анализ слов для инсайтов (только ключевые слова)
    words = re.findall(r"\b\w+\b", full_text)
    counter = Counter(words)

    insights = []
    for kw in KEYWORDS:
        if counter[kw] > 0:
            insights.append(f"Слово '{kw}' встречается {counter[kw]} раз(а)")

    # Формируем краткое резюме - простая эвристика:
    # Если есть слова "итог", "результат", "договорились" - пытаемся найти предложения с ними
    summary_sentences = []
    sentences = re.split(r'[.!?]', full_text)
    summary_keywords = ["итог", "результат", "договорились", "вывод", "решили", "согласны"]
    for sent in sentences:
        for kw in summary_keywords:
            if kw in sent:
                summary_sentences.append(sent.strip())
                break
    summary = " ".join(summary_sentences)
    if not summary:
        summary = "Резюме не обнаружено автоматически."

    return sorted(participants), insights, summary

@app.route("/", methods=["GET", "POST"])
def index():
    error = None
    participants = None
    insights = None
    summary = None
    if request.method == "POST":
        file = request.files.get("file")
        if not file:
            error = "Файл не загружен."
        else:
            try:
                content = file.read().decode("utf-8")
                participants, insights, summary = parse_dialog(content)
                if not participants:
                    error = "Не удалось определить участников разговора."
            except Exception:
                error = "Ошибка при обработке файла. Убедитесь, что файл в формате UTF-8 и является текстовым."
    return render_template_string(HTML_PAGE,
                                  error=error,
                                  participants=participants,
                                  insights=insights,
                                  summary=summary)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)