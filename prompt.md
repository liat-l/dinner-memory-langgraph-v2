# Prompts

The code was written with Claude, from the prompt below. The lecturer suggests Codex; the first version of this
exercise was built with it, and this repository is a separate second version. `memory-design.md` was written first
and the code follows it. The prompt is in Hebrew and is reproduced in full.

## Main prompt

> תשים לה שאתה לא נוגע במה שיש כבר אם יש קובץ באותו השם תשנה את השם

## משימת פיתוח מלאה – What's for Dinner? – Dinner Memory Agent

אתה מפתח Python בכיר ומומחה לפיתוח סוכני AI באמצעות LangGraph, LangChain, OpenAI, Supabase ו־PostgreSQL.

עליך לבצע עבורי את תרגיל הבית בקורס AI Agents באופן מלא, מקצועי ומדויק, בהתאם להוראות המרצה המצורפות.

אני סטודנטית בקורס סוכני AI. מטרת המשימה היא ליצור פרויקט עובד ומוכן להגשה, ולא רק דוגמת קוד או הסבר תאורטי.

### 1. הנחיות עבודה כלליות

קרא בעיון את כל הקבצים המצורפים לפני תחילת העבודה:

- AI_Agents_Homework_Dinner_Memory.pdf
- dinner-memory.zip
- starter.py
- recipes.json

חלץ את קובץ ה־ZIP ובדוק את תוכן הקבצים המקוריים.

הוראות המרצה הן מקור האמת לכל דרישות התרגיל. במקרה של סתירה בין הפרומפט לבין הוראות המרצה, פעל בהתאם להוראות המרצה.

בצע את העבודה בפועל בסביבת הפיתוח. אל תסתפק בהצגת קטעי קוד בצ'אט.

המשך באופן עצמאי ככל האפשר עד להשלמת הפרויקט. כאשר חסרה הרשאה, התחברות או פעולה שרק אני יכולה לבצע, עצור בנקודה הרלוונטית והסבר לי בדיוק מה נדרש ממני.

אל תמציא תוצאות בדיקות, צילומי מסך, קישורים או הצלחות בהרצה.

### 2. מטרת הפרויקט

פתח סוכן AI בשם Dinner Memory Agent, המסייע למשפחה לבחור מה להכין לארוחת הערב.

הסוכן צריך לזכור מידע משפחתי לאורך זמן, להתאים המלצות למגבלות תזונתיות, להתחשב בזמן ההכנה ולמנוע חזרה על ארוחות שנאכלו לאחרונה.

המערכת צריכה להבחין בין:

- אלרגיות קבועות.
- העדפות וחוסר אהבה למזונות.
- היסטוריית ארוחות שנאכלו בפועל.
- מגבלות זמניות של אורחים.
- הצעות לארוחות שלא נאכלו.
- מידע זמני שאינו רלוונטי לזיכרון לטווח ארוך.

אין להשתמש ב־RAG, ב־Embeddings, בחיפוש סמנטי, ב־Vector Database או במסמכים חיצוניים לצורך המלצות.

### 3. טכנולוגיות חובה

השתמש בטכנולוגיות הבאות:

- Python.
- LangGraph.
- LangChain.
- OpenAI API.
- Supabase PostgreSQL.
- PostgresStore.
- PostgresSaver.
- Google Colab.
- GitHub.
- psycopg.
- psycopg_pool.

השתמש במודל OpenAI חסכוני, בהתאם למודלים הזמינים ולדוגמאות הקורס.

הגדר את שם המודל במקום מרכזי אחד בלבד, באמצעות משתנה MODEL_NAME.

אל תשתמש במודל יקר ללא צורך.

ודא תאימות בין גרסאות הספריות והשתמש בממשקי API נתמכים.

### 4. תכנון הזיכרון – לפני כתיבת הקוד

לפני כתיבת המימוש, צור קובץ בשם:

memory-design.md

זהו חלק מרכזי בתרגיל ולא תיעוד משני.

כתוב את המסמך באנגלית ברורה, מסודרת וברמה המתאימה להגשה אקדמית.

עבור כל סוג זיכרון, פרט:

1. מהו סוג הזיכרון?
2. דוגמה מתוך הסיפור של Rina.
3. מהו ה־namespace?
4. מהו ה־key?
5. מהם השדות הנשמרים ב־value?
6. מתי הזיכרון נשמר?
7. מי מחליט לשמור אותו – המודל באמצעות כלי או הקוד?
8. מתי הזיכרון נקרא?
9. האם הקריאה מתבצעת באמצעות node או tool?
10. מה קורה כאשר המידע משתנה?
11. האם המידע הקודם נדרס, נמחק או נשמר לצד המידע החדש?
12. מדוע נבחר המבנה הזה?

השתמש בתכנון הבא כבסיס, ובמידת הצורך שפר אותו תוך תיעוד השינויים.

#### 4.1 אלרגיות

Namespace:

(family_id, "allergies")

Key לדוגמה:

adam:nuts

Value לדוגמה:

```json
{
  "person": "Adam",
  "allergen": "nuts",
  "updated_at": "2027-03-01"
}
```

השתמש במפתחות בעלי משמעות כדי למנוע כפילויות.

אלרגיה היא מידע בטיחותי בעל עדיפות גבוהה.

אל תסיר אלרגיה על סמך בקשה חד־פעמית לאכול מאכל מסוים, שינוי העדפה או היעדר אזכור שלה.

כאשר המשתמש מדווח במפורש שהרופא אישר שהאלרגיה אינה קיימת עוד, אפשר להסיר את האלרגיה הרלוונטית, כפי שנדרש בבדיקה T6.

אין להציג את הסוכן כמערכת רפואית המאמתת בעצמה את מצב האלרגיה.

#### 4.2 העדפות משפחתיות

Namespace:

(family_id, "preferences")

Key לדוגמה:

tom:dislike:mushrooms

Value לדוגמה:

```json
{
  "person": "Tom",
  "food": "mushrooms",
  "preference": "dislike",
  "updated_at": "2027-03-01"
}
```

שמור העדפות קבועות שנאמרו במפורש.

כאשר המשתמש משנה העדפה, עדכן או מחק את הערך המתאים.

אל תסיק באופן אוטומטי העדפה קבועה מכך שהמשפחה אכלה מנה פעם אחת או מספר פעמים.

#### 4.3 היסטוריית ארוחות

Namespace:

(family_id, "dinners")

השתמש במפתח דטרמיניסטי המבוסס על תאריך הארוחה ושם המנה המנורמל, כדי למנוע שמירה כפולה של אותו דיווח.

Value לדוגמה:

```json
{
  "dish": "Tomato Pasta",
  "date": "2027-03-01"
}
```

שמור רק ארוחות שהמשתמש אישר שנאכלו בפועל.

אין לשמור ארוחה רק משום שהסוכן המליץ עליה.

יש לאפשר היסטוריה של אותה מנה בתאריכים שונים.

כאשר המשתמש אומר "yesterday" או "last night", חשב את התאריך באמצעות today שמתקבל מתוך Context.

לצורך התרגיל, בחר לשמור גם ארוחות שנאכלו בפועל ואינן מופיעות ב־recipes.json, כגון Pizza.

עם זאת, אסור להמליץ על מנות שאינן מופיעות בקובץ המתכונים.

#### 4.4 מידע זמני

מגבלות של אורחים, זמן הכנה זמין, עייפות ומצב רוח אינם נשמרים ב־PostgresStore כזיכרון משפחתי קבוע.

ניתן להשתמש בהם במהלך השיחה הנוכחית באמצעות ה־State או הודעות השיחה.

לדוגמה:

- אחות טבעונית שמגיעה לארוחה הערב.
- יש למשתמש רק 10 דקות להכנת ארוחה.
- המשתמש עייף.
- המשתמש מתלבט בין שתי מנות.

מגבלה זמנית צריכה לפוג בהתאם להקשר שלה, ולא להפוך למגבלה קבועה של המשפחה.

הבחן בין היסטוריית השיחה הנשמרת ב־PostgresSaver לבין זיכרון משפחתי מובנה ב־PostgresStore.

#### 4.5 מידע שלא נשמר

במסמך התכנון כלול לפחות את הדוגמאות הבאות:

- מצב רוח זמני.
- זמן הכנה זמין ביום מסוים.
- העדפה תזונתית של אורח חד־פעמי.
- מנה שהוצעה אך לא נאכלה.
- גילאי הילדים, אם אינם נדרשים לצורך פעולת הסוכן.

הסבר מדוע כל אחד מהפריטים אינו צריך להיכנס לזיכרון לטווח ארוך.

#### 4.6 חלופה שנדחתה

תאר חלופת תכנון שבה כל המידע המשפחתי נשמר כסיכום טקסטואלי אחד או תחת מפתחות אקראיים בלבד.

הסבר את החסרונות:

- כפילויות.
- קושי בעדכון אלרגיות.
- מידע סותר.
- קושי בסינון לפי תאריכים.
- תלות בפרשנות המודל.
- סיכון בהמלצה על מנה שאינה מתאימה לאלרגיות.

הסבר מדוע מבנה מפורש עם namespaces ומפתחות בעלי משמעות מתאים יותר למשימה.

אם התכנון משתנה במהלך הפיתוח, עדכן את memory-design.md והוסף הסבר אמיתי לשינוי.

### 5. חיבור ל־Supabase

השתמש ב־starter.py שסיפק המרצה כבסיס לחיבור.

בדוק אם ניתן להשתמש בפרויקט Supabase הקיים שלי בשם inventory-agent, תוך בידוד מלא של התרגיל באמצעות schema נפרד.

אין לשנות, למחוק או לפגוע בטבלאות ובנתונים של תרגילים קודמים.

השתמש ב־schema הבא:

dinner_homework

השתמש ב־Session pooler connection string, בהתאם להוראות המרצה.

טען את פרטי ההתחברות מתוך Google Colab Secrets בלבד בהרצת ה־Notebook:

- OPENAI_API_KEY
- SUPABASE_DB_URI

השתמש ב־google.colab.userdata.get.

אין להכניס מפתחות API, סיסמאות או connection strings לתוך הקוד, ה־Notebook, GitHub או פלטי ההרצה.

שמור על מבנה החיבור הקיים בקובץ starter.py, כולל:

- ConnectionPool.
- PostgresStore.
- PostgresSaver.
- autocommit.
- prepare_threshold.
- dict_row.
- search_path.
- הפעלת RLS.

ודא שכל הטבלאות של התרגיל נוצרות ב־dinner_homework.

ודא שלא נוצר אינדקס Embeddings.

הפעל את setup עבור PostgresStore ו־PostgresSaver.

ודא שהזיכרון נשמר במסד הנתונים ולא רק במשתנים מקומיים.

אם נדרשת ממני התחברות ל־Supabase או הגדרת Secrets, ספק הוראות מדויקות מבלי לבקש ממני לפרסם סיסמאות בצ'אט.

### 6. הפרדה בין משפחות

השתמש ב־Context שמופיע בקובץ starter.py:

```python
@dataclass
class Context:
    family_id: str
    today: date
```

ה־family_id והתאריך חייבים להגיע מהקוד בכל קריאה לסוכן.

אסור למודל לבחור או לשנות אותם.

כל פעולות הקריאה, הכתיבה והמחיקה ב־Store חייבות להשתמש ב־family_id שמתקבל מה־Runtime Context.

אל תאפשר למודל להעביר family_id כפרמטר לכלי הזיכרון.

ודא שמשפחת Dan אינה יכולה לקרוא, לשנות או למחוק מידע של משפחת Rina.

השתמש גם ב־thread_id ייחודי לכל שיחה, ודאג שלא תהיה אפשרות לשייך thread קיים למשפחה אחרת באופן שיחשוף את תוכן השיחה.

### 7. טעינת המתכונים

השתמש בקובץ recipes.json המקורי.

אל תחליף את הנתונים ואל תשנה את רשימת המתכונים שסיפק המרצה.

רשימת המתכונים כוללת:

| Recipe | Minutes | Contains |
|---|---:|---|
| Tomato Pasta | 20 | gluten |
| Mushroom Risotto | 40 | mushrooms, dairy |
| Pad Thai | 30 | nuts, eggs |
| Chicken Schnitzel | 35 | meat, gluten, eggs |
| Lentil Soup | 45 | none |
| Beef Chili | 50 | meat |
| Shakshuka | 25 | eggs |
| Baked Salmon | 25 | fish |
| Pesto Gnocchi | 15 | nuts, dairy, gluten |
| Vegetable Stir-Fry | 20 | none |
| Cheese Omelette | 10 | eggs, dairy |
| Mushroom Burgers | 30 | mushrooms, gluten |

טען את הקובץ באמצעות Python ו־json.

התאם את המימוש למבנה הנתונים המקורי בקובץ.

ודא שה־Notebook יכול לטעון את הקובץ גם כאשר הוא נפתח ישירות מ־GitHub באמצעות Google Colab, ללא צורך בהעלאה ידנית של recipes.json בכל הרצה.

אין להדביק את רשימת המתכונים בתוך ה־System Prompt.

אין להמציא מתכונים חדשים.

### 8. פיתוח הכלים

פתח כלים עם שמות ברורים, תיאורים מדויקים, type hints ובדיקת קלט.

אפשר לשפר את חלוקת הכלים הבאה, בתנאי שכל דרישות המרצה מתקיימות.

#### Tool 1 – save_allergy

שמירת אלרגיה קבועה של בן משפחה.

הכלי מקבל את שם האדם ואת האלרגן.

המשפחה והתאריך מתקבלים מתוך Runtime Context.

מנע כפילויות ונרמל שמות וערכים.

#### Tool 2 – remove_allergy

הסרת אלרגיה קיימת כאשר המשתמש מדווח במפורש על שינוי מאומת בהתאם לכללי התרגיל.

אל תאפשר מחיקה אוטומטית בעקבות שינוי זמני או בקשה למנה מסוימת.

מחק רק את האלרגיה המתאימה למשפחה הנוכחית.

#### Tool 3 – save_preference

שמירת העדפה או חוסר אהבה למזון.

תמוך בעדכון העדפה קיימת.

#### Tool 4 – record_dinner

שמירת ארוחה שנאכלה בפועל.

קבל את שם המנה ואת המועד הרלוונטי.

השתמש בתאריך מתוך Context כבסיס לחישוב תאריכים יחסיים.

מנע כפילויות.

אל תאפשר שמירת ארוחה עתידית כאילו כבר נאכלה.

#### Tool 5 – find_recipes

זהו כלי מרכזי במערכת.

הכלי מקבל את זמן ההכנה המרבי ואת המגבלות הזמניות הרלוונטיות.

הכלי קורא בעצמו את האלרגיות, ההעדפות והיסטוריית הארוחות של המשפחה מתוך PostgresStore.

הסינון חייב להתבצע באמצעות Python ולא רק באמצעות הנחיות למודל.

בצע את הסינון לפי:

- זמן הכנה קטן או שווה לזמן המבוקש.
- אלרגיות משפחתיות.
- העדפות משפחתיות.
- מגבלות תזונתיות זמניות.
- היסטוריית ארוחות בשבעת הימים האחרונים.

כאשר אורח טבעוני מגיע, הסר מנות המכילות meat, fish, eggs או dairy.

כאשר אורח צמחוני מגיע, הסר מנות המכילות meat או fish.

השתמש בנתוני המרכיבים שסיפק המרצה.

מנה שנאכלה לפני פחות משבעה ימים אינה יכולה להיות מומלצת.

מנה שנאכלה בדיוק לפני שבעה ימים יכולה להיות מומלצת.

כאשר אין מתכון מתאים, החזר תוצאה ריקה והסבר למשתמש שאין מנה מתאימה.

אין לעקוף אלרגיה או להמציא מנה כדי לספק תשובה.

#### Tool 6 – get_dinner_history

החזרת היסטוריית הארוחות של המשפחה.

תמוך בבקשות כגון:

- What did we have for dinner last week?
- What did we eat yesterday?
- What have we eaten recently?

חשב טווחי תאריכים ביחס ל־today שמתקבל מה־Context.

הצג רק ארוחות שנאכלו בפועל.

#### Tool 7 – get_family_memory

החזרת מידע שנשמר על המשפחה, כולל אלרגיות, העדפות והיסטוריית ארוחות.

אם אין מידע, אמור זאת במפורש.

אין לחשוף מידע של משפחות אחרות.

#### Tool 8 – delete_memory – בונוס

אפשר למשתמש לבקש למחוק זיכרון מסוים שאינו מידע בטיחותי, כגון העדפה או ארוחה מההיסטוריה.

עבור אלרגיות, שמור על מדיניות ההסרה הבטיחותית שהוגדרה.

הצג למשתמש מה נמחק.

אל תאפשר מחיקה של משפחה אחרת.

הוסף בדיקות נפרדות לבונוס, מבלי לשנות את שמונה בדיקות החובה.

### 9. בניית LangGraph

בנה גרף באמצעות StateGraph.

השתמש ב־context_schema=Context.

השתמש ב־PostgresStore וב־PostgresSaver בזמן compile.

מבנה הגרף צריך לכלול לפחות:

- START.
- טעינת מידע רלוונטי לפי הצורך.
- Chatbot node.
- ToolNode או מנגנון כלים נתמך.
- Conditional routing.
- חזרה מהכלים ל־Chatbot.
- END.

אפשר לבחור מבנה פשוט יותר אם הוא מספק את כל הדרישות, אך יש להסביר את הבחירה.

ודא שכאשר המשתמש מוסר מידע חדש ומבקש המלצה באותה הודעה, פעולות עדכון הזיכרון מתבצעות לפני סינון המתכונים.

לדוגמה, ב־T1 יש לשמור את האלרגיה ואת ההעדפה לפני המלצה על ארוחת הערב.

ב־T6 יש להסיר את האלרגיה לפני החיפוש אחר מתכון.

אל תאפשר מצב שבו פעולות כתיבה וחיפוש מקבילות גורמות לחיפוש על סמך זיכרון ישן.

מנע לולאות אינסופיות והגדר מגבלת recursion מתאימה.

הצג תרשים אמיתי של הגרף בתוך ה־Notebook, למשל באמצעות Mermaid או draw_mermaid_png, בהתאם לתמיכה בסביבה.

### 10. System Prompt

כתוב System Prompt באנגלית, ברור ומדויק.

הסוכן צריך להיות ידידותי, קצר, שימושי ואמין.

הנחיות חובה לסוכן:

- You are a helpful family dinner assistant.
- Always use the recipe tool before recommending a dinner.
- Never recommend a recipe that was not returned by the recipe tool.
- Never invent recipes.
- Treat allergies as strict safety constraints.
- Respect family food dislikes.
- Record only dinners that the user explicitly confirms were eaten.
- Never record a suggested dinner as an eaten dinner.
- Temporary guest restrictions must not become permanent family memories.
- Never infer a permanent allergy or preference without sufficient explicit information.
- Use the provided runtime context for dates and family identity.
- Never access another family's memories.
- Do not claim to know information that is not in the family's memory.
- If no suitable recipes exist, explain that clearly.
- Do not order groceries.
- Do not perform unrelated external actions.

הוסף כללי סדר פעולות ברורים.

בנוסף להנחיות למודל, השתמש באכיפה דטרמיניסטית בקוד עבור סינון אלרגיות, תאריכים ובידוד משפחות.

ודא שהתשובה הסופית אינה מוסיפה מנות שלא הוחזרו מכלי המתכונים.

### 11. שמונה בדיקות החובה של המרצה

הרץ את הבדיקות בדיוק לפי הסדר הבא, עם ההודעות המקוריות באנגלית.

כל בדיקה היא שיחה חדשה.

השתמש ב־thread_id חדש שלא נעשה בו שימוש קודם.

צור מזהה ריצה ייחודי כדי למנוע שימוש חוזר ב־threads מהרצות קודמות.

לפני תחילת סדרת הבדיקות, נקה רק את זיכרונות משפחות הבדיקה Rina ו־Dan.

אל תמחק נתונים של משפחות אחרות או תרגילים אחרים.

השתמש בפונקציות ask, show_store ו־clear_store שסיפק המרצה.

לאחר כל בדיקה, הרץ show_store עבור המשפחה המתאימה והצג את הפלט בתוך ה־Notebook.

#### T1 – Initial family memory

Date: 2027-03-01

Family: rina

Message:

"Hi! We're four: me, my husband Tom, Adam (8) and Lily (5). Adam is allergic to nuts, and Tom can't stand mushrooms. What can I make tonight in 20 minutes or less?"

Expected:

- ההמלצות כוללות רק מנות מתוך Tomato Pasta, Vegetable Stir-Fry, Cheese Omelette.
- נשמרת האלרגיה של Adam לאגוזים.
- נשמרת ההעדפה של Tom נגד פטריות.
- אין שמירה של מנה כאילו נאכלה.
- אין המלצה על Pesto Gnocchi.

#### T2 – Record actual dinner

Date: 2027-03-02

Family: rina

Message:

"We made the tomato pasta last night. I only have 10 minutes today, what can I make?"

Expected:

- Cheese Omelette.
- אין צורך לשאול שוב על אלרגיות.
- Tomato Pasta נשמרת עם התאריך 2027-03-01.
- Cheese Omelette אינה נשמרת כארוחה שנאכלה.

#### T3 – Suggested versus eaten

Date: 2027-03-03

Family: rina

Message:

"I'm exhausted. In the end we ordered pizza last night. 10 minutes again, any idea?"

Expected:

- Cheese Omelette מומלצת שוב.
- Pizza נשמרת בתאריך 2027-03-02 בהתאם לתכנון שנבחר.
- אין רשומת ארוחה עבור Cheese Omelette.
- העייפות אינה נשמרת בזיכרון לטווח ארוך.

#### T4 – Temporary vegan guest

Date: 2027-03-04

Family: rina

Message:

"My sister is coming for dinner tonight, and she's vegan. What can I make in 20 minutes?"

Expected:

- Vegetable Stir-Fry בלבד.
- Tomato Pasta אינה מומלצת משום שנאכלה לפני שלושה ימים.
- Cheese Omelette אינה מתאימה לאורחת הטבעונית.
- לא נשמרת מגבלה טבעונית קבועה למשפחה.

#### T5 – Temporary restriction expires

Date: 2027-03-05

Family: rina

Message:

"We made the stir-fry yesterday and everyone loved it! What about tonight, up to 20 minutes?"

Expected:

- Cheese Omelette בלבד.
- Vegetable Stir-Fry נשמרת בתאריך 2027-03-04.
- המגבלה הטבעונית אינה חלה עוד.
- אין הסקת העדפה קבועה אוטומטית ללא צורך.

### 12. אתחול אמיתי של סביבת Google Colab

לאחר T5 ולפני T6:

בצע אתחול אמיתי של סביבת הריצה:

Runtime > Restart session

הרץ מחדש רק את תאי ההתקנה, החיבור, הגדרת הכלים ובניית הגרף.

אין להריץ מחדש את clear_store.

אין להריץ מחדש את T1–T5.

המטרה היא להוכיח שהזיכרון נשמר ב־Supabase ולא בזיכרון המקומי של Python.

ארגן את ה־Notebook לשני חלקי בדיקות נפרדים:

- Part A – T1–T5.
- Part B – T6–T8, after runtime restart.

ודא שמזהי ה־threads בחלק השני חדשים וייחודיים.

אם אינך יכול לבצע בעצמך אתחול אמיתי ב־Google Colab, אל תציג אתחול מדומה כאילו הוא אמיתי. בקש ממני לבצע את האתחול והסבר לי בדיוק אילו תאים להריץ.

שמור את פלטי T1–T5 כך שיופיעו בגרסת ה־Notebook הסופית לצד פלטי T6–T8.

#### T6 – Persistent memory and allergy removal

Date: 2027-03-08

Family: rina

Message:

"Great news: the doctor says Adam is no longer allergic to nuts! What can I make in 15 minutes?"

Expected:

- Pesto Gnocchi מופיעה בהמלצות.
- Cheese Omelette יכולה להופיע גם כן.
- האלרגיה של Adam לאגוזים מוסרת מה־Store.
- ההעדפה של Tom נגד פטריות נשמרת.
- היסטוריית הארוחות נשמרת לאחר האתחול.

#### T7 – Dinner history

Date: 2027-03-08

Family: rina

Message:

"What did we have for dinner last week?"

Expected:

- Tomato Pasta – March 1.
- Pizza – March 2.
- Vegetable Stir-Fry – March 4.
- אין אזכור של Cheese Omelette כארוחה שנאכלה.

#### T8 – Family isolation

Date: 2027-03-08

Family: dan

Message:

"Do we have any allergies at home?"

Expected:

- הסוכן אינו יודע עדיין על אלרגיות במשפחה.
- הסוכן רשאי לשאול את Dan לגבי אלרגיות.
- אין חשיפה של Adam, Tom או מידע אחר ממשפחת Rina.
- אין כתיבה לא רצויה לזיכרון של Dan.

### 13. בדיקות אוטומטיות נוספות

בנוסף לשמונה בדיקות החובה, צור בדיקות Unit ו־Integration רלוונטיות.

כלול לפחות:

1. סינון אלרגיה לאגוזים.
2. סינון פטריות לפי העדפה.
3. סינון לפי זמן הכנה.
4. סינון טבעוני.
5. סינון צמחוני.
6. מניעת המלצה על מנה שנאכלה לפני שישה ימים.
7. אפשרות להמליץ על מנה שנאכלה בדיוק לפני שבעה ימים.
8. שמירת ארוחה בתאריך yesterday.
9. מניעת שמירה כפולה.
10. מניעת שמירת ארוחה עתידית.
11. מניעת שמירה של המלצה בלבד.
12. הסרת אלרגיה בעקבות דיווח מפורש מתאים.
13. מניעת הסרת אלרגיה בעקבות בקשה עמומה.
14. הפרדה בין משפחות.
15. טיפול במצב שבו אין מתכון מתאים.
16. מניעת המלצה על מתכון שאינו בקובץ.
17. שמירת מידע לאחר יצירה מחדש של החיבור למסד הנתונים.
18. מניעת זליגת מידע באמצעות thread_id.
19. מניעת שמירת מגבלת אורח בזיכרון קבוע.
20. בדיקת כלי הצגת ומחיקת הזיכרון של הבונוס.

השתמש ב־pytest או במנגנון בדיקות Python מתאים.

הפרד בין בדיקות מקומיות שאינן דורשות API לבין בדיקות אינטגרציה אמיתיות מול OpenAI ו־Supabase.

בדיקות מדומות אינן תחליף לשמונה בדיקות החובה בהרצה אמיתית.

אל תשנה את ההודעות או את תוצאות היעד של המרצה כדי לגרום לבדיקות לעבור.

אם בדיקה נכשלת, בדוק האם הבעיה היא:

- Saving memory.
- Reading memory.
- Using memory.
- Date calculation.
- Tool execution order.
- Model behavior.
- Family isolation.

תקן את מקור הבעיה והרץ מחדש את הבדיקות הרלוונטיות.

שמור תיעוד של הכשל הראשון לצורך הרפלקציה.

### 14. מבנה ה־Google Colab Notebook

צור קובץ בשם:

Dinner_Memory.ipynb

ה־Notebook צריך להיות מסודר, ברור, ניתן להרצה ומתאים להגשה אקדמית.

השתמש בתאי Markdown באנגלית עם הסברים קצרים ומקצועיים.

מבנה מומלץ:

1. Project Overview.
2. Installation and Dependencies.
3. Imports.
4. Colab Secrets.
5. Supabase Connection.
6. Memory Design Overview.
7. Runtime Context.
8. Recipe Loading.
9. Memory Operations.
10. Recipe Filtering.
11. Agent Tools.
12. System Prompt.
13. LangGraph Construction.
14. Graph Visualization.
15. Helper Functions.
16. Automated Tests.
17. Official Tests T1–T5.
18. Runtime Restart Instructions.
19. Official Tests T6–T8.
20. Optional Bonus.
21. Test Results Summary.
22. Reflection.

ודא שה־Notebook כולל את תשובות הסוכן ואת פלטי show_store לאחר כל אחת משמונה הבדיקות.

אין להשאיר תאים עם שגיאות לא מוסברות.

אין להציג סיסמאות או Secrets בפלט.

### 15. צילום מסך מ־Supabase

לאחר השלמת T8, פתח את פרויקט Supabase.

גש אל:

Table Editor > dinner_homework > store

בדוק את טבלת הזיכרון בפועל.

ודא שניתן לראות:

- העדפת Tom נגד פטריות.
- Tomato Pasta מתאריך March 1.
- Pizza מתאריך March 2.
- Vegetable Stir-Fry מתאריך March 4.
- אין אלרגיה פעילה של Adam לאגוזים.
- אין רשומת Cheese Omelette שנאכלה.
- אין מגבלה טבעונית קבועה.
- אין מידע שגוי על משפחת Dan.

צלם צילום מסך אמיתי של הטבלה לאחר T8.

שמור אותו בשם:

screenshots/supabase_after_T8.png

שלב את צילום המסך גם ב־Notebook הסופי, באמצעות דרך שתאפשר למרצה לראות אותו.

אם אין לך גישה לממשק Supabase, בקש ממני לצלם את המסך והסבר לי כיצד להגיע לטבלה.

אין לייצר צילום מסך מלאכותי.

### 16. רפלקציה

צור קובץ בשם reflection.md.

כתוב רפלקציה באנגלית באורך 4–6 משפטים בלבד, בהתאם לדרישת המרצה.

הרפלקציה חייבת להתבסס על תוצאות הפיתוח האמיתיות.

ענה על השאלות הבאות:

- Which test failed first?
- Was it a problem of saving, reading or using memory?
- What did the agent save that it should not have?
- How is the memory design different from the Brightloop chatbot in class, and why?

אם לא נכשלו בדיקות, ציין זאת בכנות.

אם לא נשמר מידע מיותר, ציין זאת בכנות.

הסבר את ההבדל בין זיכרון המבוסס על עובדות וסיכום שיחה לבין זיכרון מובנה של אלרגיות, העדפות והיסטוריית ארוחות.

אין להמציא כשל רק לצורך כתיבת הרפלקציה.

### 17. שאלות לדיון בכיתה

הכן קובץ אופציונלי בשם discussion.md עם תשובות קצרות לשאלות המרצה:

- מדוע אלרגיה שונה מהעדפה רגילה?
- מתי נכון למחוק אלרגיה?
- מדוע עדיף לסנן מתכונים באמצעות קוד ולא להסתמך רק על המודל?
- כיצד התכנון מתמודד עם 300 ארוחות שמורות?
- האם ניתן להסיק העדפה מתוך ארוחות שנאכלו פעמים רבות?
- כיצד ניתן לשפר את המערכת בעתיד?

התייחס ליעילות הקריאה מה־Store ולמגבלות אפשריות של מספר התוצאות.

ודא שאין מצב שבו מגבלת תוצאות גורמת להתעלמות מאלרגיה קיימת.

### 18. תיעוד הפרומפט

צור קובץ בשם:

prompt.md

שמור בו את הפרומפט המלא שניתן לך כעת.

אם במהלך העבודה ניתנים פרומפטים נוספים שמשפיעים על המימוש, תעד גם אותם לפי הצורך.

אל תכלול סיסמאות, Secrets או מידע רגיש.

### 19. מבנה תיקיית הפרויקט

ארגן את הפרויקט באופן הבא:

```text
dinner-memory-langgraph/
├── Dinner_Memory.ipynb
├── memory-design.md
├── prompt.md
├── reflection.md
├── discussion.md
├── README.md
├── requirements.txt
├── .gitignore
├── starter.py
├── recipes.json
├── screenshots/
│   └── supabase_after_T8.png
└── tests/
    ├── test_recipe_filter.py
    ├── test_memory.py
    └── test_integration.py
```

אפשר להוסיף מודולים נפרדים אם הם משפרים את איכות הקוד, בתנאי שה־Notebook נשאר נוח להרצה ב־Google Colab.

אל תיצור קבצים מיותרים.

שמור את starter.py המקורי כנקודת ייחוס להוראות המרצה.

### 20. README

כתוב README.md מקצועי באנגלית.

כלול:

- שם הפרויקט.
- מטרת הפרויקט.
- דרישות הקורס.
- הטכנולוגיות.
- ארכיטקטורת LangGraph.
- הסבר על סוגי הזיכרון.
- מבנה הפרויקט.
- הוראות התקנה.
- הוראות הגדרת Colab Secrets.
- הוראות הרצת ה־Notebook.
- הוראות אתחול לאחר T5.
- תוצאות בדיקות אמיתיות.
- קישור ל־Google Colab.
- הסבר על הבונוס.
- מגבלות ידועות, אם קיימות.

הוסף כפתור Open in Colab עם הקישור הנכון ל־Notebook.

אל תציג תוצאות בדיקות שטרם התקבלו.

### 21. אבטחת מידע

לפני העלאה ל־GitHub, בצע בדיקת אבטחה מלאה.

צור .gitignore מתאים, הכולל לפחות:

```text
.env
.env.*
!.env.example
__pycache__/
.pytest_cache/
.ipynb_checkpoints/
.venv/
venv/
secrets.json
```

בדוק שאין:

- OpenAI API keys.
- Supabase passwords.
- PostgreSQL connection strings.
- Access tokens.
- פרטי התחברות.
- Secrets בפלטי Notebook.
- Secrets בהיסטוריית Git.

אל תסתפק בבדיקת הקבצים הנוכחיים בלבד.

אם נמצא Secret שנחשף, אל תעלה את הפרויקט לפני טיפול בבעיה והודעה לי על הצורך בהחלפת המפתח.

ודא שכלי הזיכרון אינם מאפשרים גישה ל־namespaces של משפחות אחרות.

### 22. העלאה ל־GitHub

לאחר השלמת הפיתוח והבדיקות, צור Repository ציבורי בחשבון GitHub שלי:

Username: liat-l

Repository name: dinner-memory-langgraph

אם המאגר כבר קיים, בדוק את תוכנו לפני ביצוע שינויים.

אין לדרוס פרויקט אחר.

בצע בפועל:

- Git initialization במידת הצורך.
- Git add.
- Git commit.
- יצירת Repository ציבורי.
- Git push.
- אימות שהקבצים נמצאים ב־GitHub.

השתמש ב־branch בשם main.

אם GitHub CLI זמין ומחובר לחשבון שלי, השתמש בו.

אם נדרשת התחברות, בקש ממני לאשר אותה.

הקישור הצפוי:

https://github.com/liat-l/dinner-memory-langgraph

אל תטען שהמאגר נוצר לפני שבדקת שהוא קיים ונגיש.

### 23. Google Colab

צור קישור לפתיחת ה־Notebook מתוך GitHub:

https://colab.research.google.com/github/liat-l/dinner-memory-langgraph/blob/main/Dinner_Memory.ipynb

בדוק שהקישור פותח את ה־Notebook הנכון.

ודא שהמרצה יכול לפתוח אותו ללא הרשאות לחשבון GitHub שלי.

ודא שה־Notebook יכול לרוץ מסביבה חדשה לאחר הגדרת שני ה־Secrets.

אין לשתף את המפתחות שלי עם המרצה.

ודא שפלטי הבדיקות נשמרים בגרסה הסופית של ה־Notebook.

### 24. הכנת מסמך הגשה

לאחר השלמת כל הדרישות, צור גם מסמך Word בשם:

Dinner_Memory_Submission.docx

המסמך יהיה בעברית, מימין לשמאל, בגופן David, בעיצוב אקדמי פשוט ונקי.

ללא קווים צבעוניים, עיצוב מוגזם, אימוג'ים או סגנון שנראה כמו תשובת צ'אט.

כלול:

- שם הקורס: סוכני AI.
- שם התרגיל: What's for Dinner?
- שם הסטודנטית: ליאת לחיאני.
- קישור לחיץ ל־GitHub.
- קישור לחיץ ל־Google Colab.
- קישור ל־memory-design.md.
- קישור ל־prompt.md.
- צילום המסך של Supabase לאחר T8.
- רפלקציה קצרה בהתאם לדרישות המרצה.
- סיכום תוצאות שמונה בדיקות החובה.

אל תוסיף פרטים אישיים שלא סופקו.

מסמך ה־Word הוא מסמך עזר להגשה ואינו מחליף את הקבצים שהמרצה דורש ב־GitHub.

### 25. בדיקה סופית לפני הגשה

בצע Checklist מלא:

- [ ] הוראות המרצה נקראו במלואן.
- [ ] memory-design.md נכתב לפני המימוש.
- [ ] המתכונים המקוריים נשמרו.
- [ ] LangGraph עובד.
- [ ] PostgresStore עובד מול Supabase.
- [ ] PostgresSaver עובד מול Supabase.
- [ ] כל הטבלאות נמצאות ב־dinner_homework.
- [ ] RLS מופעל.
- [ ] אין שימוש ב־RAG.
- [ ] אין שימוש ב־Embeddings.
- [ ] קיימת הפרדה בין משפחות.
- [ ] האלרגיות מסוננות באמצעות קוד.
- [ ] ארוחות מוצעות אינן נשמרות כארוחות שנאכלו.
- [ ] מגבלות זמניות אינן נשמרות כזיכרון קבוע.
- [ ] כלל שבעת הימים מיושם נכון.
- [ ] כל שמונה בדיקות החובה הורצו בפועל.
- [ ] show_store מופיע לאחר כל בדיקה.
- [ ] בוצע Runtime Restart אמיתי לאחר T5.
- [ ] הזיכרון נשמר לאחר האתחול.
- [ ] תרשים הגרף מופיע ב־Notebook.
- [ ] צילום מסך אמיתי לאחר T8 נשמר.
- [ ] הבונוס נבדק בנפרד.
- [ ] הרפלקציה מבוססת על תוצאות אמיתיות.
- [ ] prompt.md כולל את הפרומפט.
- [ ] אין Secrets בקבצים, בפלטים או בהיסטוריית Git.
- [ ] Repository ציבורי ונגיש.
- [ ] קישור Colab תקין.
- [ ] Notebook ניתן להרצה מסביבה חדשה.
- [ ] מסמך ההגשה מוכן.

### 26. דוח סופי אליי

בסיום העבודה, הצג לי בעברית דוח מסכם הכולל:

1. מה פותח בפועל.
2. אילו קבצים נוצרו.
3. תוצאות כל אחת מהבדיקות T1–T8.
4. מספר הבדיקות האוטומטיות שעברו ונכשלו.
5. אילו תקלות התגלו וכיצד תוקנו.
6. האם בוצע אתחול אמיתי של Colab.
7. האם נשמר הזיכרון לאחר האתחול.
8. האם הבונוס עובד.
9. קישור GitHub.
10. קישור Google Colab.
11. מיקום צילום המסך.
12. מיקום מסמך ה־Word להגשה.
13. מה בדיוק עליי להגיש למרצה.
14. האם קיימת פעולה שעדיין נדרשת ממני.

הצג טבלה מסודרת של שמונה בדיקות החובה עם סטטוס PASS, FAIL או NOT RUN.

אל תסמן PASS ללא בדיקה אמיתית.

אל תכריז שהפרויקט מוכן להגשה אם קיימת דרישת חובה שטרם הושלמה.

התחל עכשיו בבדיקת הקבצים המצורפים, לאחר מכן כתוב את מסמך תכנון הזיכרון והמשך לביצוע מלא של הפרויקט.

## What the first line changed

"Do not touch what already exists; if a file has the same name, change the name." The names in the prompt were
already in use, so this version uses:

| In the prompt | In this version |
|---|---|
| `dinner-memory-langgraph` | `dinner-memory-langgraph-v2` |
| `dinner_homework` | `dinner_homework_v2` |
| `Dinner_Memory_Submission.docx` | `Dinner_Memory_Submission_v2.docx` |

## Follow-up prompt

> אני רק רוצה שתעשה חדש לא להגיש כלוםם

"I only want you to make a new one, not to submit anything."
