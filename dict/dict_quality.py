#!/usr/bin/env python3
"""Shared quality rules for the local EN→RU dictionary.

Used by build-dict.py (full rebuild) and dict-maintenance.py (in-place repair):

* a curated table for function words and everyday tech vocabulary, because
  Wiktionary has no Russian translation for "the", "an", "of" and friends;
* a filter for junk examples ("Synonym: …", archaic long s, 300-char quotes);
* the `ru_def` column: a short Russian explanation, filled lazily by the server.
"""

import re

STRESS = re.compile("[̀-ͯ]")
JUNK_EX = re.compile(r"^(Near-?)?(Synonym|Meronym|Hyponym|Holonym|Coordinate|Antonym|Related|Derived)", re.I)
BAD_CHARS = re.compile("[ſ̀-ͯ]")
MAX_EX = 120
MAX_DEF = 220

POS_RU = {
    "article": "артикль", "preposition": "предлог", "conjunction": "союз", "pronoun": "местоимение",
    "determiner": "определитель", "adverb": "наречие", "adjective": "прилагательное", "verb": "глагол",
    "noun": "существительное", "numeral": "числительное",
}

# Short Russian explanations: instant and offline, no machine translation needed.
HINTS = {'the': '"the" ставится перед известным предметом: the book we discussed.', 'a': '"a" ставится перед новым, неизвестным предметом: a book.', 'an': '"an" — то же, что "a", но перед гласным звуком: an apple.', 'of': 'показывает принадлежность: the colour of the sky = цвет неба.', 'to': 'направление или цель: go to work; I want to learn.', 'in': 'внутри чего-то: in the box; in December.', 'on': 'на поверхности или день недели: on the table; on Monday.', 'at': "точка во времени или месте: at 5 o'clock; at the door.", 'by': 'кем сделано действие (в пассиве): written by Ivan.', 'for': 'для кого-то или сколько времени: for you; for two hours.', 'with': 'вместе с кем-то или чем-то: with a friend.', 'from': 'откуда или от кого: from Moscow; from my boss.', 'about': 'тема разговора или примерное количество: a book about cats.', 'after': 'после: after lunch.', 'before': 'до: before the meeting.', 'not': 'отрицание перед глаголом: I do not know.', 'no': 'нет, или "никакой" перед существительным: no time.', 'if': 'условие: if it rains, we stay home.', 'until': 'до момента, и потом действие меняется: wait until Monday.', 'while': 'пока одно длится, происходит другое: while I worked, he slept.', 'because': 'причина: I stayed because it rained.', 'than': 'сравнение: better than before.', 'so': 'поэтому, или "так": it rained, so we stayed.', 'as': 'как, в роли: work as a developer.', 'is': 'форма "be" для he/she/it: he is ready.', 'are': 'форма "be" для you/we/they: they are ready.', 'was': 'прошлое от "is": it was cold.', 'were': 'прошлое от "are": they were late.', 'be': 'инфинитив глагола "быть": I want to be ready.', 'have': 'иметь, или строит Perfect: I have finished.', 'has': 'то же для he/she/it: she has finished.', 'had': 'прошлое "have", Past Perfect: I had finished.', 'do': 'делать, или строит вопрос: do you know?', 'does': 'то же для he/she/it: does he know?', 'did': 'прошлое "do": did you know?', 'will': 'будущее время: I will call you.', 'would': 'вежливость или сослагательное: I would go.', 'can': 'умение или возможность: I can swim.', 'could': 'прошлое "can" или вежливая просьба: could you help?', 'should': 'совет: you should rest.', 'must': 'сильная обязанность: you must stop.', 'may': 'разрешение или вероятность: it may rain.', 'might': 'слабая вероятность: it might work.', 'it': 'предмет, животное, погода, время: it is raining.', 'this': 'близкий предмет: this book.', 'that': 'далёкий предмет, или союз "что": I think that it works.', 'i': 'говорящий о себе; всегда с большой буквы.', 'you': 'собеседник, один или много: you are right.', 'we': 'я и другие: we agree.', 'they': 'они, или "люди вообще": they say so.', 'he': 'он, мужчина или мальчик.', 'she': 'она, женщина или девочка.', 'plugin': 'добавка к программе, которая расширяет её функции: word-popup plugin.', 'popup': 'маленькое окно поверх страницы: hovering shows a popup.', 'hover': 'держать мышь над элементом, не нажимая: hover over the word.', 'tooltip': 'подсказка, которая появляется при наведении.', 'token': 'единица, которой модель считает стоимость ответа.', 'prompt': 'текст, который ты отправляешь модели.', 'cache': 'сохранённый ответ, чтобы не запрашивать снова: cached forever.', 'fallback': 'запасной путь, если основной не сработал.', 'dictionary': 'словарь: the local dictionary answers in 2 ms.', 'lemma': 'начальная форма слова: "checked" → lemma "check".', 'gloss': 'короткое объяснение значения слова.', 'caret': 'мигающая палочка в тексте; точка, где стоит курсор.', 'highlight': 'цветная заливка, которая отмечает что-то: the word is highlighted.', 'server': 'программа, которая отвечает на запросы: dict-server on port 8791.', 'client': 'программа, которая делает запрос: the plugin runs in the client.', 'session': 'сессия, один разговор с моделью.', 'profile': 'профиль, набор настроек и плагинов.', 'patch': 'файл-заплатка, который меняет конфигурацию.', 'bundle': 'набор пакетов, которые грузятся вместе.', 'instant': 'происходит сразу, без ожидания: an instant lookup.', 'fragile': 'хрупкий, легко ломается: a fragile design.', 'userscript': 'скрипт для браузера, который ставится через Tampermonkey.', 'stopword': 'служебное слово вроде "the", "of", "and".', 'inflected': 'изменённая форма слова: "checked" — inflected form of "check".'}


def curated_gloss(word, ru, pos):
    """Russian explanation for a curated word: hand-written if we have one."""
    hint = HINTS.get(word, "")
    if hint:
        return hint
    return "%s: %s" % (POS_RU.get(pos, pos), ru)


# word -> (Russian, part of speech). Curated by hand: these are the words a
# reader needs on every screen and Wiktionary happens to omit.
CURATED = {
    # articles, prepositions, conjunctions
    "the": ("определённый артикль", "article"),
    "a": ("неопределённый артикль", "article"),
    "an": ("неопределённый артикль (перед гласной)", "article"),
    "of": ("из; принадлежность (родительный падеж)", "preposition"),
    "to": ("к; в; чтобы (перед глаголом)", "preposition"),
    "in": ("в; внутри", "preposition"),
    "on": ("на; включён", "preposition"),
    "at": ("в; у; при", "preposition"),
    "by": ("кем; посредством; у", "preposition"),
    "for": ("для; за; в течение", "preposition"),
    "with": ("с; вместе с", "preposition"),
    "from": ("от; из", "preposition"),
    "about": ("о; около", "preposition"),
    "after": ("после", "preposition"),
    "before": ("до; перед", "preposition"),
    "over": ("над; через", "preposition"),
    "under": ("под", "preposition"),
    "between": ("между", "preposition"),
    "and": ("и", "conjunction"),
    "or": ("или", "conjunction"),
    "but": ("но", "conjunction"),
    "if": ("если", "conjunction"),
    "then": ("тогда; затем", "adverb"),
    "than": ("чем", "conjunction"),
    "because": ("потому что", "conjunction"),
    "while": ("пока; в то время как", "conjunction"),
    "until": ("до тех пор, пока не", "conjunction"),
    "so": ("поэтому; так", "conjunction"),
    "as": ("как; в качестве", "conjunction"),
    # question words
    "when": ("когда", "adverb"),
    "where": ("где; куда", "adverb"),
    "what": ("что; какой", "pronoun"),
    "which": ("который", "pronoun"),
    "who": ("кто; который", "pronoun"),
    "whose": ("чей", "pronoun"),
    "how": ("как", "adverb"),
    "why": ("почему", "adverb"),
    # negation and particles
    "not": ("не", "adverb"),
    "no": ("нет; никакой", "determiner"),
    "yes": ("да", "adverb"),
    "just": ("просто; только что", "adverb"),
    "also": ("также", "adverb"),
    "only": ("только", "adverb"),
    "very": ("очень", "adverb"),
    "still": ("всё ещё", "adverb"),
    "already": ("уже", "adverb"),
    "yet": ("ещё; однако", "adverb"),
    "again": ("снова", "adverb"),
    "now": ("сейчас", "adverb"),
    "up": ("вверх; выше", "adverb"),
    "down": ("вниз; ниже", "adverb"),
    "out": ("наружу; вне", "adverb"),
    "off": ("с; выключено", "adverb"),
    # auxiliaries and modals
    "be": ("быть", "verb"),
    "is": ("есть; является", "verb"),
    "are": ("есть; являются", "verb"),
    "was": ("был", "verb"),
    "were": ("были", "verb"),
    "been": ("был (причастие)", "verb"),
    "being": ("будучи", "verb"),
    "have": ("иметь", "verb"),
    "has": ("имеет", "verb"),
    "had": ("имел", "verb"),
    "do": ("делать", "verb"),
    "does": ("делает", "verb"),
    "did": ("делал", "verb"),
    "can": ("мочь", "verb"),
    "could": ("мог; мог бы", "verb"),
    "will": ("будет; воля", "verb"),
    "would": ("бы; стал бы", "verb"),
    "shall": ("должен; следует", "verb"),
    "should": ("следует", "verb"),
    "may": ("может; разрешено", "verb"),
    "might": ("возможно; мог бы", "verb"),
    "must": ("должен", "verb"),
    # pronouns
    "i": ("я", "pronoun"),
    "you": ("ты; вы", "pronoun"),
    "he": ("он", "pronoun"),
    "she": ("она", "pronoun"),
    "it": ("это; оно", "pronoun"),
    "we": ("мы", "pronoun"),
    "they": ("они", "pronoun"),
    "me": ("меня; мне", "pronoun"),
    "him": ("его; ему", "pronoun"),
    "her": ("её; ей", "pronoun"),
    "us": ("нас; нам", "pronoun"),
    "them": ("их; им", "pronoun"),
    "my": ("мой", "determiner"),
    "your": ("твой; ваш", "determiner"),
    "his": ("его", "determiner"),
    "its": ("его; её", "determiner"),
    "our": ("наш", "determiner"),
    "their": ("их", "determiner"),
    "this": ("этот", "determiner"),
    "that": ("тот; что", "determiner"),
    "these": ("эти", "determiner"),
    "those": ("те", "determiner"),
    "each": ("каждый", "determiner"),
    "every": ("каждый", "determiner"),
    "both": ("оба", "determiner"),
    "all": ("все; весь", "determiner"),
    "any": ("любой; сколько-нибудь", "determiner"),
    "some": ("немного; некоторые", "determiner"),
    "other": ("другой", "adjective"),
    "same": ("тот же", "adjective"),
    "more": ("больше", "adverb"),
    "most": ("самый; большинство", "adverb"),
    "one": ("один", "numeral"),
    "two": ("два", "numeral"),
    # everyday verbs and nouns
    "get": ("получать; становиться", "verb"),
    "got": ("получил", "verb"),
    "make": ("делать; создавать", "verb"),
    "made": ("сделал", "verb"),
    "use": ("использовать", "verb"),
    "used": ("использовал", "verb"),
    "need": ("нуждаться; нужно", "verb"),
    "want": ("хотеть", "verb"),
    "know": ("знать", "verb"),
    "think": ("думать", "verb"),
    "see": ("видеть", "verb"),
    "look": ("смотреть", "verb"),
    "say": ("говорить", "verb"),
    "said": ("сказал", "verb"),
    "go": ("идти", "verb"),
    "went": ("пошёл", "verb"),
    "come": ("приходить", "verb"),
    "came": ("пришёл", "verb"),
    "take": ("брать", "verb"),
    "give": ("давать", "verb"),
    "put": ("класть", "verb"),
    "find": ("находить", "verb"),
    "tell": ("рассказывать", "verb"),
    "ask": ("спрашивать", "verb"),
    "work": ("работать; работа", "verb"),
    "time": ("время; раз", "noun"),
    "way": ("путь; способ", "noun"),
    "thing": ("вещь", "noun"),
    "day": ("день", "noun"),
    "good": ("хороший", "adjective"),
    "bad": ("плохой", "adjective"),
    "big": ("большой", "adjective"),
    "small": ("маленький", "adjective"),
    "new": ("новый", "adjective"),
    "old": ("старый", "adjective"),
    "first": ("первый", "adjective"),
    "last": ("последний", "adjective"),
    "next": ("следующий", "adjective"),
    # everyday technical vocabulary
    "plugin": ("плагин; расширение", "noun"),
    "popup": ("всплывающее окно", "noun"),
    "tooltip": ("подсказка при наведении", "noun"),
    "hover": ("наведение мышью", "noun"),
    "browser": ("браузер", "noun"),
    "clickable": ("кликабельный", "adjective"),
    "api": ("программный интерфейс (API)", "noun"),
    "url": ("адрес страницы (URL)", "noun"),
    "html": ("HTML-разметка", "noun"),
    "css": ("CSS-стили", "noun"),
    "javascript": ("JavaScript", "noun"),
    "dom": ("объектная модель документа (DOM)", "noun"),
    "token": ("токен (единица оплаты модели)", "noun"),
    "prompt": ("запрос к модели", "noun"),
    "cache": ("кэш", "noun"),
    "fallback": ("запасной вариант", "noun"),
    "dictionary": ("словарь", "noun"),
    "server": ("сервер", "noun"),
    "client": ("клиент", "noun"),
    "session": ("сессия", "noun"),
    "profile": ("профиль", "noun"),
    "bundle": ("сборка; пакет файлов", "noun"),
    "patch": ("патч; заплатка", "noun"),
    "launch": ("запускать", "verb"),
    "script": ("скрипт", "noun"),
    "userscript": ("пользовательский скрипт", "noun"),
    "highlight": ("подсветка", "noun"),
    "caret": ("текстовый курсор (каретка)", "noun"),
    "lemma": ("начальная форма слова", "noun"),
    "inflected": ("изменённая форма слова", "adjective"),
    "stopword": ("служебное слово", "noun"),
    "gloss": ("краткое объяснение значения", "noun"),
    "artifact": ("готовый файл; артефакт", "noun"),
    "deploy": ("выкатывать; разворачивать", "verb"),
    "endpoint": ("точка входа API", "noun"),
    "pipeline": ("конвейер", "noun"),
    "commit": ("коммит; фиксация изменений", "noun"),
    "branch": ("ветка", "noun"),
    "merge": ("слияние", "noun"),
    "review": ("проверка; ревью", "noun"),
    "backlog": ("список задач", "noun"),
    "instant": ("мгновенный", "adjective"),
    "fragile": ("хрупкий; ненадёжный", "adjective"),
    "implementation": ("реализация; воплощение", "noun"),
    "requirement": ("требование", "noun"),
    "parser": ("анализатор; парсер", "noun"),
    "inbox": ("входящие", "noun"),
    "productivity": ("продуктивность", "noun"),
}


def clean_example(text):
    """Drop junk examples, archaic glyphs and over-long quotes."""
    text = (text or "").strip()
    if not text or JUNK_EX.match(text) or BAD_CHARS.search(text):
        return ""
    text = STRESS.sub("", text)
    if len(text) > MAX_EX:
        cut = text[:MAX_EX]
        dot = cut.rfind(". ")
        text = cut[: dot + 1] if dot > 40 else cut.rsplit(" ", 1)[0] + "…"
    return text.strip()


def clean_def(text):
    text = (text or "").strip()
    if not text or JUNK_EX.match(text):
        return ""
    return STRESS.sub("", text)[:MAX_DEF]


# Second batch: everyday technical vocabulary. Wiktionary usually knows the word
# but puts a rarer sense first, which reads badly in a 320 px popup.
_EXTRA_CURATED = {
    "backup": ("резервная копия; резерв", "noun"),
    "feature": ("функция; возможность", "noun"),
    "issue": ("проблема; задача в трекере", "noun"),
    "build": ("сборка; собирать", "verb"),
    "rollback": ("откат к прошлой версии", "noun"),
    "config": ("настройки; конфигурация", "noun"),
    "hook": ("хук; перехватчик события", "noun"),
    "query": ("запрос к базе данных", "noun"),
    "migration": ("миграция; перенос данных", "noun"),
    "library": ("библиотека готового кода", "noun"),
    "framework": ("фреймворк; каркас программы", "noun"),
    "package": ("пакет; набор файлов", "noun"),
    "request": ("запрос", "noun"),
    "response": ("ответ", "noun"),
    "error": ("ошибка", "noun"),
    "log": ("журнал; лог", "noun"),
    "path": ("путь к файлу", "noun"),
    "folder": ("папка", "noun"),
    "version": ("версия", "noun"),
    "install": ("устанавливать", "verb"),
    "setup": ("настройка; установка", "noun"),
    "enable": ("включать", "verb"),
    "disable": ("отключать", "verb"),
    "restart": ("перезапуск; перезапускать", "verb"),
    "update": ("обновление; обновлять", "noun"),
    "release": ("выпуск; релиз", "noun"),
    "bug": ("ошибка в программе", "noun"),
    "fix": ("исправление; исправлять", "verb"),
    "tool": ("инструмент", "noun"),
    "agent": ("агент; программа, которая действует сама", "noun"),
    "memory": ("память", "noun"),
    "context": ("контекст; что модель помнит в разговоре", "noun"),
    "ui": ("интерфейс (UI)", "noun"),
    "button": ("кнопка", "noun"),
    "input": ("ввод; входные данные", "noun"),
    "output": ("вывод; результат", "noun"),
}

_EXTRA_HINTS = {
    "backup": "сохранённая копия данных на случай потери: make a backup first.",
    "feature": "новая возможность продукта: a new feature in the app.",
    "issue": "задача или проблема в трекере: open an issue.",
    "build": "превращение кода в готовую программу: the build failed.",
    "rollback": "вернуть прошлую версию, когда новая сломалась.",
    "config": "файл или набор настроек программы.",
    "hook": "перехватчик: код, который срабатывает на событие.",
    "query": "вопрос к базе данных: a slow query.",
    "migration": "перенос данных или схемы на новую версию.",
    "library": "готовый код, который подключают к своему.",
    "framework": "каркас, внутри которого пишут программу.",
    "package": "набор файлов, который ставят одной командой.",
    "request": "запрос от клиента к серверу.",
    "response": "ответ сервера на запрос.",
    "error": "сообщение о сбое: a 401 error.",
    "log": "файл с записями о том, что делала программа.",
    "path": "адрес файла в файловой системе.",
    "folder": "папка с файлами.",
    "version": "номер выпуска программы: version 2.0.",
    "install": "поставить программу на компьютер.",
    "setup": "первичная настройка после установки.",
    "enable": "включить что-то выключенное.",
    "disable": "выключить что-то включённое.",
    "restart": "закрыть и запустить снова.",
    "update": "поставить новую версию поверх старой.",
    "release": "выпуск новой версии для людей.",
    "bug": "ошибка, из-за которой программа ведёт себя не так.",
    "fix": "убрать ошибку: fix the bug.",
    "tool": "инструмент; отдельная программа для одной задачи.",
    "agent": "программа, которая сама делает шаги за тебя.",
    "memory": "память; то, что сохраняется между сессиями.",
    "context": "то, что модель видит в текущем разговоре.",
    "ui": "то, что видит и нажимает человек.",
    "button": "кнопка в интерфейсе.",
    "input": "то, что подают на вход программе.",
    "output": "то, что программа выдаёт.",
}

CURATED.update(_EXTRA_CURATED)
HINTS.update(_EXTRA_HINTS)


# Third batch: short English words whose first dictionary sense is a non-computer
# one, which reads wrong in a developer's chat.
_EXTRA_CURATED_3 = {
    "terminal": ("терминал; командная строка; клемма", "noun"),
    "window": ("окно", "noun"),
    "tab": ("вкладка; табуляция", "noun"),
    "key": ("ключ; клавиша", "noun"),
    "panel": ("панель", "noun"),
    "frame": ("каркас; кадр", "noun"),
    "shell": ("оболочка; командная оболочка", "noun"),
    "port": ("порт", "noun"),
    "run": ("запускать; запуск", "verb"),
    "map": ("отображение; словарь соответствий", "noun"),
}
_EXTRA_HINTS_3 = {
    "terminal": "место, где вводят команды (терминал), а не аэровокзал.",
    "window": "окно программы.",
    "tab": "вкладка в интерфейсе или отступ клавишей Tab.",
    "key": "ключ (в словаре, в настройках) или клавиша.",
    "panel": "панель: боковая часть интерфейса.",
    "frame": "каркас; в браузере — один кадр анимации.",
    "shell": "оболочка: программа, где вводят команды.",
    "port": "порт: число, по которому программа принимает соединения.",
    "run": "запустить: run the script.",
    "map": "отображение «ключ → значение»; или карта.",
}

CURATED.update(_EXTRA_CURATED_3)
HINTS.update(_EXTRA_HINTS_3)


# Fourth batch: explanations for every remaining curated word, so no fake
# "<part of speech>: <translations>" line is ever shown to the reader.
_EXTRA_HINTS_4 = {
    "again": "ещё раз, снова: try again.",
    "all": "всё, все: all the words on the page.",
    "already": "уже: it is already done.",
    "also": "тоже, кроме того: I also need help.",
    "and": "соединяет слова и фразы: you and me.",
    "any": "любой; в вопросе и отрицании: any questions?",
    "api": "набор функций, через которые одна программа говорит с другой.",
    "artifact": "готовый результат работы: файл, отчёт, сборка.",
    "ask": "спрашивать, просить: ask a question.",
    "backlog": "список задач, которые ждут своей очереди.",
    "bad": "плохой, негодный.",
    "been": "форма be после have: I have been there.",
    "being": "будучи; прямо сейчас: it is being built.",
    "between": "между двумя вещами: between you and me.",
    "big": "большой.",
    "both": "оба: both options work.",
    "branch": "ветка в git: a feature branch.",
    "browser": "программа для интернета: Chrome is a browser.",
    "but": "но, однако.",
    "came": "пришёл, приехал (прошлое от come).",
    "clickable": "такой, по которому можно кликнуть.",
    "come": "приходить: come here.",
    "commit": "сохранённая точка в истории git.",
    "css": "язык описания внешнего вида страницы.",
    "day": "день, сутки.",
    "deploy": "выкатить готовую версию на сервер.",
    "dom": "дерево элементов страницы, с которым работает JS.",
    "down": "вниз; не работает: the server is down.",
    "each": "каждый по отдельности: each word.",
    "endpoint": "конкретный адрес API: GET /lookup.",
    "every": "каждый, все вместе: every day.",
    "find": "находить: find the error.",
    "first": "первый.",
    "get": "получать, становиться: get a result.",
    "give": "давать: give me time.",
    "go": "идти, ехать: go home.",
    "good": "хороший.",
    "got": "получил (прошлое от get).",
    "her": "её, ей — о женщине.",
    "him": "его, ему — о мужчине.",
    "his": "его — принадлежит мужчине.",
    "how": "как: how it works.",
    "html": "язык разметки страницы.",
    "implementation": "то, как идея сделана в коде.",
    "inbox": "входящие: письма или файлы, которые ждут разбора.",
    "its": "его, её — принадлежит предмету: the app and its settings.",
    "javascript": "язык программирования в браузере.",
    "just": "просто; только что.",
    "know": "знать: I know the answer.",
    "last": "последний, прошлый.",
    "launch": "запустить программу.",
    "look": "смотреть: look at the code.",
    "made": "сделал (прошлое от make).",
    "make": "делать, создавать.",
    "me": "меня, мне.",
    "merge": "соединить ветки или правки.",
    "more": "больше.",
    "most": "большинство; самый.",
    "my": "мой.",
    "need": "нужно; нуждаться.",
    "new": "новый.",
    "next": "следующий.",
    "now": "сейчас.",
    "off": "выключено; с поверхности: turn it off.",
    "old": "старый.",
    "one": "один.",
    "only": "только.",
    "or": "или.",
    "other": "другой.",
    "our": "наш.",
    "out": "наружу; закончилось: time is out.",
    "over": "над; закончилось: the call is over.",
    "parser": "программа, которая разбирает текст по правилам.",
    "pipeline": "цепочка шагов, где результат одного идёт в следующий.",
    "productivity": "сколько полезного успеваешь за время.",
    "put": "класть, ставить.",
    "requirement": "то, что обязательно должно быть сделано.",
    "review": "посмотреть чужую работу и написать замечания.",
    "said": "сказал (прошлое от say).",
    "same": "тот же самый.",
    "say": "говорить, сказать.",
    "script": "файл с командами, который запускают.",
    "see": "видеть; понимать: I see your point.",
    "shall": "должен — формально, в предложениях.",
    "small": "маленький.",
    "some": "немного, некоторые.",
    "still": "всё ещё.",
    "take": "брать: take a break.",
    "tell": "рассказывать, сообщать: tell me more.",
    "their": "их.",
    "them": "их, им.",
    "then": "тогда, затем.",
    "these": "эти.",
    "thing": "вещь.",
    "think": "думать, считать.",
    "those": "те.",
    "time": "время; раз: one more time.",
    "two": "два.",
    "under": "под.",
    "up": "вверх; работает: the server is up.",
    "url": "адрес страницы в интернете.",
    "us": "нас, нам.",
    "use": "использовать.",
    "used": "использовал; бывший.",
    "very": "очень.",
    "want": "хотеть.",
    "way": "способ; путь.",
    "went": "пошёл, поехал (прошлое от go).",
    "what": "что; какой.",
    "when": "когда.",
    "where": "где, куда.",
    "which": "который — выбор из нескольких.",
    "who": "кто; который — о человеке.",
    "whose": "чей.",
    "why": "почему.",
    "work": "работать; работа.",
    "yes": "да.",
    "yet": "ещё — в отрицании и вопросе; однако.",
    "your": "твой, ваш.",
}

HINTS.update(_EXTRA_HINTS_4)

# Round five: a hint that only repeats the translation ("yes" -> "да") adds
# nothing — the popup showed the same text twice. These are real notes instead.
_EXTRA_HINTS_5 = {
    "under": "предлог места: под чем-то — under the table.",
    "or": "выбор из двух: tea or coffee.",
    "when": "вопрос «когда?» и союз времени: when I came in, he left.",
    "whose": "вопрос о владельце: whose bag is this?",
    "why": "вопрос о причине: why are you late?",
    "yes": "согласие; в быстрой речи чаще звучит yeah.",
    "only": "стоит перед тем, что ограничивает: only two files left.",
    "very": "усиливает прилагательное, но не глагол: very good, но не very like.",
    "still": "действие продолжается до сих пор: I still work here.",
    "now": "в этот момент; обычно с Present Continuous: I am working now.",
    "my": "притяжательное перед существительным: my book.",
    "our": "притяжательное «наш»: our team.",
    "their": "притяжательное «их»: their code.",
    "these": "множественное от this: these files.",
    "those": "множественное от that: those days.",
    "other": "не тот, а другой: the other file; others = другие.",
    "more": "сравнительная степень или количество: more time.",
    "one": "числительное «один», или замена существительного: the red one.",
    "two": "числительное; существительное после него во множественном: two files.",
    "use": "применять что-то: use this tool.",
    "want": "сильное желание; после него to + глагол: I want to learn.",
    "thing": "любой предмет или дело: a strange thing happened.",
    "good": "качество; сравнительная — better, превосходная — the best.",
    "big": "размер; сравнительная — bigger.",
    "small": "размер; small talk — светский разговор.",
    "new": "недавно появившийся; news — это новости, а не множественное от new.",
    "old": "возраст или «прежний»: my old laptop is slow.",
    "first": "первый по порядку: first of all; at first — сначала.",
    "next": "следующий: next week, без предлога.",
}

HINTS.update(_EXTRA_HINTS_5)

# Round five, second half: another 14 hints only repeated the translation.
_EXTRA_HINTS_6 = {
    "then": "потом по времени, или «тогда» в условии: then we left; if so, then yes.",
    "where": "вопрос о месте и союз места: where do you work?",
    "what": "вопрос о вещи; в восклицании — «какой!»: what a day!",
    "just": "совсем недавно (just now) или «всего лишь»: just one file.",
    "me": "меня / мне — форма I после глагола и предлога: call me.",
    "us": "нас / нам — форма we: help us.",
    "them": "их / им — форма they: I saw them.",
    "your": "притяжательное «твой, ваш»: your report.",
    "some": "некоторое количество в утверждении: some files; в вопросе обычно any.",
    "most": "больше половины: most people; или превосходная степень: the most useful.",
    "make": "создавать результат: make a decision; do — про действие вообще.",
    "need": "нуждаться; в вопросе и отрицании часто need to: you need to rest.",
    "work": "работать и работа; о механизме — «работает»: the script works.",
    "way": "способ (the way to do it) или путь (on the way home).",
}

HINTS.update(_EXTRA_HINTS_6)

_WORDY = re.compile(r"[^\wа-яё]+")


def curated_gloss(word, ru, pos):
    """Russian explanation for a curated word.

    Only a hand-written hint counts as an explanation: a line like
    "существительное: день" is not an explanation, so it is not shown. A hint
    that repeats one of the translations is dropped for the same reason — the
    popup would print the same line twice.
    """
    hint = HINTS.get(word, "")
    if not hint:
        return ""
    bare = _WORDY.sub("", hint.lower())
    senses = {_WORDY.sub("", part.lower()) for part in re.split(r"[;,]", ru)}
    if bare in senses:
        return ""
    # "делать, создавать." next to the translation "делать; создавать" is the
    # same line twice: a short hint must add something the translation lacks
    pieces = [part for part in re.split(r"[;,]", hint) if part.strip()]
    if len(hint.split()) <= 4 and all(_WORDY.sub("", part.lower()) in senses for part in pieces):
        return ""
    return hint

# Round six: words his own notes and transcripts use, which the Wiktionary
# extract simply does not contain. Without them the popup shows an empty card.
_EXTRA_CURATED_7 = {
    "workspace": ("рабочее пространство; папка проекта", "noun"),
    "backend": ("бэкенд; серверная часть", "noun"),
    "frontend": ("фронтенд; клиентская часть", "noun"),
    "roadmap": ("план развития; дорожная карта", "noun"),
    "worktree": ("отдельная рабочая копия git-репозитория", "noun"),
    "entrypoint": ("точка входа; файл, с которого стартует программа", "noun"),
    "photo": ("фотография; фото", "noun"),
    "dev": ("разработчик; режим разработки (dev)", "noun"),
    "cli": ("командная строка; интерфейс командной строки", "noun"),
    "src": ("исходники; папка source", "noun"),
    "tmp": ("временная папка", "noun"),
    "stdout": ("стандартный поток вывода", "noun"),
    "stderr": ("стандартный поток ошибок", "noun"),
    "json": ("текстовый формат данных в виде пар ключ-значение", "noun"),
    "yaml": ("текстовый формат конфигов с отступами", "noun"),
    "dict": ("словарь; тип данных «ключ → значение»", "noun"),
    "len": ("длина; функция для размера строки или списка", "noun"),
    "diff": ("разница между двумя версиями файла", "noun"),
    "inline": ("встроенный в строку, без переноса", "adjective"),
}

_EXTRA_HINTS_7 = {
    "workspace": "папка или контекст, где идёт работа: open the project workspace.",
    "backend": "часть программы на сервере: the backend answers in 0.5 ms.",
    "frontend": "часть программы в браузере: the frontend draws the popup.",
    "roadmap": "план на месяцы вперёд: the roadmap has three milestones.",
    "worktree": "git worktree — вторая папка того же репозитория на другой ветке.",
    "entrypoint": "файл, который запускается первым: main.py is the entrypoint.",
    "photo": "снимок; в коде — папка или файл с фотографиями.",
    "dev": "сокращение от developer или development: run it in dev mode.",
    "cli": "программа с командами в терминале: the dsh CLI installs plugins.",
    "src": "сокращение от source: папка с исходным кодом.",
    "tmp": "сокращение от temporary: временные файлы, их можно удалять.",
    "stdout": "куда программа печатает обычный вывод: print goes to stdout.",
    "stderr": "куда программа печатает ошибки: errors go to stderr.",
    "json": "формат данных: {\"word\": \"cat\"} — это JSON.",
    "yaml": "формат конфигов с отступами вместо скобок: cordis.patch.yml.",
    "dict": "словарь: в Python {\"a\": 1}; в SQLite таблица «ключ → значение».",
    "len": "длина: len(word) — число символов в слове.",
    "diff": "список изменений: git diff shows what changed.",
    "inline": "внутри строки, без отдельного блока: an inline function.",
}

CURATED.update(_EXTRA_CURATED_7)
HINTS.update(_EXTRA_HINTS_7)
