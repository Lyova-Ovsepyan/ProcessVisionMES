"""Пересборка отчёта и презентации из актуальных metrics/benchmark проекта."""
import json, re, subprocess
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from pptx import Presentation
from pptx.util import Inches, Pt as PPTPt
from pptx.dml.color import RGBColor as PRGB
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs';data=json.loads((ROOT/'data/models.json').read_text(encoding='utf-8'))
bench=[]
for line in (DOC/'OPENMP_MEASUREMENTS.txt').read_text().splitlines():
 m=re.match(r'(1|2|4|8)\s*\|\s*([0-9.]+)\s*\|\s*([0-9.]+)',line)
 if m:bench.append((int(m.group(1)),float(m.group(2)),float(m.group(3))))
# DOCX report
d=Document();sec=d.sections[0];sec.top_margin=Cm(2);sec.bottom_margin=Cm(2);sec.left_margin=Cm(2.5);sec.right_margin=Cm(1.5)
style=d.styles['Normal'];style.font.name='Arial';style.font.size=Pt(11)
for name in ['Title','Heading 1','Heading 2']:
 d.styles[name].font.name='Arial';d.styles[name].font.color.rgb=RGBColor(20,54,94)

def center(text,size=14,bold=False):
 p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;r=p.add_run(text);r.bold=bold;r.font.size=Pt(size);return p
def heading(t):d.add_heading(t,level=1)
def para(t):d.add_paragraph(t)
def table(headers,rows):
 t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.alignment=WD_TABLE_ALIGNMENT.CENTER
 for c,x in zip(t.rows[0].cells,headers):c.text=str(x)
 for row in rows:
  cells=t.add_row().cells
  for c,x in zip(cells,row):c.text=str(x);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
 return t
center('МИНИСТЕРСТВО ОБРАЗОВАНИЯ И НАУКИ',12,True);center('КУРСОВАЯ РАБОТА',18,True);center('по дисциплине «Параллельное программирование»',12);center('ProcessVision MES — MES-модуль мониторинга технологических показателей с предиктивной аналитикой',15,True)
for x in ['Вариант: 1','Выполнили: __________________________________________','Группа: ______________________________________________','Проверил: ____________________________________________']:center(x,12)
center('2026',12);d.add_page_break()
heading('1. Постановка задачи');para('Требуется разработать настольный MES-модуль, объединяющий исторические измерения четырёх технологических параметров, нормативные границы, статистику отклонений и прогноз риска выхода за норматив на горизонте 15 минут. В рамках проекта используются синтетические данные, поэтому приложение является учебным прототипом.')
heading('2. Цель и задачи');para('Цель — реализовать понятное Qt-приложение для просмотра технологических рядов и раннего обнаружения отклонений. Задачи: создать SQLite-схему; реализовать выбор тегов и интервала; построить тренды и нормативные границы; рассчитать сводки и CSV; обучить Ridge-модели; выполнить параллельную обработку OpenMP; измерить ускорение.')
heading('3. Используемые технологии');table(['Технология','Назначение'],[['C++17, Qt 6 Widgets','Настольный интерфейс и бизнес-логика'],['Qt SQL, SQLite','Хранение тегов, нормативов и измерений'],['Qt Charts','Графики фактических рядов, порогов и прогноза'],['Python, NumPy, scikit-learn','Генерация данных, обучение Ridge, MAE/RMSE'],['OpenMP','Параллельные циклы и редукция'],['CMake','Сборка приложения и benchmark']])
heading('4. Архитектура приложения');para('MainWindow отвечает за элементы управления, график, таблицу и экспорт. Database инкапсулирует подключение SQLite и параметризованные запросы. Analytics выполняет расчёт статистики, агрегирование и инференс Ridge по сохранённым коэффициентам. Скрипты Python создают БД и обучают модели; во время работы GUI Python не требуется.')
heading('5. Структура базы данных');table(['Таблица','Поля и связи'],[['tags','id, code, name, unit, nominal — описание тега'],['thresholds','tag_id (FK, UNIQUE), low, high — отдельные нормативные пороги'],['measurements','id, tag_id (FK), ts, value; индекс по tag_id и ts']]);para('В демонстрационной базе присутствуют TEMP_01 (температура), PRES_01 (давление), FLOW_01 (расход), CONC_01 (концентрация).')
heading('6. Интерфейс');para('Пользователь выделяет один или несколько тегов с помощью Ctrl/Shift, задаёт временной интервал и число потоков 1/2/4/8. На общем графике отображаются фактические измерения, верхняя и нижняя нормативные линии, прогноз и границы ±1.96σ. Таблица содержит число эпизодов, максимальное отклонение, время вне нормы и MAE/RMSE. CSV экспортирует строки по всем выделенным тегам.')
heading('7. Алгоритм прогнозирования');para('Для каждого тега формируется вектор пяти последних измерений [y(t), y(t−1), …, y(t−4)]. Ridge-регрессия обучается предсказывать значение через 15 минут. Обучающие цели расположены строго до временной границы 80% ряда, тестовые — начиная с неё; MAE, RMSE и σ вычисляются только на тестовой части. C++ восстанавливает оценку через 15 минут из коэффициентов JSON. Для отображения между последним фактом и конечной оценкой строится линейная интерполяция. Предупреждение выдаётся, если значения этой прогнозной траектории пересекают low/high, с номером минуты и направлением.')
heading('8. Применение OpenMP');para('OpenMP используется в трёх местах: parallel for считает сводку каждого независимого тега; отдельный parallel for с reduction агрегирует сводки при обновлении интервала; parallel for выполняет инференс моделей для выбранных тегов. Каждая итерация пишет в свой элемент QVector, а агрегирование выполняется через reduction, поэтому общей конкурентной записи в результаты нет. Число потоков выбирается в GUI.')
heading('9. Тестирование и результаты ML');para('Генератор и обучение были запущены в среде подготовки архива. Создано 5760 измерений (24 часа × 4 тега при шаге 1 минута). Временное тестирование использует последние 20% целевых временных точек.')
rows=[]
for code,m in data['metrics'].items():rows.append([code,f"{m['MAE']:.4f}",f"{m['RMSE']:.4f}",m['train_samples'],m['test_samples']])
table(['Тег','MAE','RMSE','Train','Test'],rows)
heading('10. Benchmark OpenMP');para('Фактический запуск: Linux x86_64, GCC, AMD EPYC 9V74; контейнеру доступны 3 логических CPU. Нагрузка — 12 млн итераций с sin/sqrt и OpenMP reduction. Ускорение S(p)=T(1)/T(p).')
table(['Потоки','Время, с','Ускорение'],[[n,f'{t:.6f}',f'{s:.3f}×'] for n,t,s in bench]);para('При 8 потоках наблюдается снижение ускорения из-за превышения доступных 3 vCPU и накладных расходов. Это измерение относится к среде подготовки, а не к компьютеру студентов; перед защитой рекомендуется повторить benchmark на целевом ПК.')
heading('11. Ограничения');para('Набор данных синтетический. Время вне нормы оценивается по временным меткам соседних измерений. Прогнозная линия является линейной интерполяцией между последним фактом и Ridge-оценкой через 15 минут, а не серией 15 независимых прогнозов. Полоса ±1.96σ — приближённая оценка неопределённости. Приложение не предназначено для промышленного управления.')
heading('12. Вывод');para('Реализован учебный прототип ProcessVision MES с SQLite, Qt Widgets/Charts, многовыбором тегов, сводной статистикой, CSV, Ridge-прогнозом и OpenMP в трёх вычислительных этапах. Скрипты генерации и обучения воспроизводят БД и метрики. Для итоговой демонстрации необходимо собрать приложение с Qt 6 на целевом компьютере, сделать настоящие скриншоты и повторить benchmark.')
d.save(DOC/'REPORT.docx')
# PPTX 9 slides, navy style
prs=Presentation();prs.slide_width= Inches(13.333);prs.slide_height= Inches(7.5)
NAVY=PRGB(9,20,43);BLUE=PRGB(25,75,135);CYAN=PRGB(53,190,220);WHITE=PRGB(242,247,255);MUTED=PRGB(170,190,215)
def slide(title,sub=None):
 s=prs.slides.add_slide(prs.slide_layouts[6]);bg=s.background.fill;bg.solid();bg.fore_color.rgb=NAVY
 sh=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,0,0,prs.slide_width, Inches(.12));sh.fill.solid();sh.fill.fore_color.rgb=CYAN;sh.line.fill.background()
 box=s.shapes.add_textbox(Inches(.65), Inches(.38), Inches(12), Inches(.65));p=box.text_frame.paragraphs[0];p.text=title;p.font.size=PPTPt(28);p.font.bold=True;p.font.color.rgb=WHITE
 if sub:
  b=s.shapes.add_textbox(Inches(.68), Inches(1.05), Inches(12), Inches(.4));p=b.text_frame.paragraphs[0];p.text=sub;p.font.size=PPTPt(12);p.font.color.rgb=MUTED
 return s
def text(s,x,y,w,h,txt,size=18,color=WHITE,bold=False):
 b=s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h));tf=b.text_frame;tf.word_wrap=True
 for i,line in enumerate(txt.split('\n')):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.size=PPTPt(size);p.font.color.rgb=color;p.font.bold=bold;p.space_after=PPTPt(10)
def card(s,x,y,w,h,title,body):
 sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=BLUE;sh.line.color.rgb=CYAN
 text(s,x+.2,y+.15,w-.4,.4,title,17,CYAN,True);text(s,x+.2,y+.68,w-.4,h-.8,body,14)
s=slide('ProcessVision MES','Вариант 1 · MES-модуль мониторинга технологических показателей с предиктивной аналитикой')
text(s,.9,2.1,7,1.3,'Курсовой проект\nКоманда: __________________________\nГруппа: __________  Преподаватель: __________',20)
card(s,9,2,3.3,2.4,'Ключевая идея','История → нормативы → статистика → прогноз на 15 минут')
s=slide('Проблема и цель','Единая витрина технологических данных вместо разрозненных измерений')
card(s,.8,1.8,5.7,3.6,'Проблема','Оператор поздно замечает отклонение. Данные датчиков и лабораторных анализов разрознены.')
card(s,6.8,1.8,5.7,3.6,'Цель','Объединить четыре параметра, показать нормативы, посчитать отклонения и предупредить о прогнозируемом выходе.')
s=slide('Команда и технологии','Укажите реальные ФИО и роли перед защитой')
card(s,.8,1.7,3.7,3.8,'Команда','Участник 1: __________________\nРоль: интерфейс / демонстрация')
card(s,4.8,1.7,3.7,3.8,'Команда','Участник 2: __________________\nРоль: БД / ML / OpenMP')
card(s,8.8,1.7,3.7,3.8,'Стек','C++17 · Qt 6 Widgets/Charts\nQt SQL · SQLite · OpenMP\nPython · scikit-learn · CMake')
s=slide('Архитектура и данные','Данные хранятся локально в SQLite')
card(s,.7,1.7,3.7,3.7,'SQLite','tags — описание тегов\nthresholds — low/high\nmeasurements — история')
card(s,4.8,1.7,3.7,3.7,'C++ / Qt','MainWindow — интерфейс\nDatabase — SQL\nAnalytics — статистика и прогноз')
card(s,8.9,1.7,3.7,3.7,'Python','Генерация синтетики\nОбучение Ridge\nЭкспорт коэффициентов и метрик JSON')
s=slide('Работающее приложение','Вставьте настоящий скриншот окна после сборки на Qt 6')
sh=s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(.8), Inches(1.65), Inches(11.7), Inches(4.9));sh.fill.solid();sh.fill.fore_color.rgb=PRGB(20,35,62);sh.line.color.rgb=CYAN
text(s,1.2,3.2,10.9,1.2,'МЕСТО ДЛЯ НАСТОЯЩЕГО СКРИНШОТА\nНе заменять макетом. Покажите выбор тегов, интервал, график и сводку.',20,CYAN,True)
s=slide('Прогнозирование Ridge','Пять лагов → прогноз значения через 15 минут → проверка пересечения порога')
card(s,.8,1.7,3.7,3.5,'Вход','Последние 5 значений\nОтдельная модель для каждого тега')
card(s,4.8,1.7,3.7,3.5,'Оценка','Ridge Regression\nВременной split: первые 80% train, последние 20% test')
card(s,8.8,1.7,3.7,3.5,'Выход','Линия до +15 мин\nПолоса ±1.96σ\nПредупреждение с минутой пересечения')
s=slide('OpenMP и Qt: что показать в коде','Три независимых параллельных этапа')
card(s,.7,1.7,3.8,3.8,'OpenMP','parallel for: сводка по тегам\nparallel for + reduction: агрегаты\nparallel for: инференс моделей')
card(s,4.8,1.7,3.8,3.8,'Qt Widgets','QListWidget — multi-select\nQDateTimeEdit — интервал\nQPushButton clicked → slots\nQTableWidget — сводка')
card(s,8.9,1.7,3.8,3.8,'Qt Charts / SQL','QLineSeries — тренды и пороги\nQChartView — график\nQSqlDatabase/QSqlQuery — SQLite')
s=slide('Результаты ML и benchmark','Метрики получены запуском генератора и обучения в среде подготовки')
rows=[]
for c,m in data['metrics'].items():rows.append(f"{c}: MAE {m['MAE']:.3f} · RMSE {m['RMSE']:.3f}")
text(s,.8,1.55,5.7,3.5,'КАЧЕСТВО МОДЕЛИ\n'+'\n'.join(rows),17)
text(s,6.8,1.55,5.7,3.7,'OPENMP: время / ускорение\n'+'\n'.join(f'{n} поток.: {t:.4f} c / {sp:.2f}×' for n,t,sp in bench)+'\nКонтейнер: 3 vCPU; 8 потоков — oversubscription.',17)
s=slide('Итоги и подготовка к защите','Подтверждение требований и честные ограничения')
text(s,.9,1.7,11.5,4.5,'✓ SQLite: tags, thresholds, measurements\n✓ Qt: несколько тегов, интервал, графики, нормативы, сводка, CSV\n✓ Ridge: 15 минут, временной тест, MAE/RMSE, прогнозная полоса и предупреждение\n✓ OpenMP: три параллельных этапа, выбор потоков, benchmark\n\nПеред защитой: собрать на Qt 6 Windows, вставить реальные скриншоты, повторить benchmark на ПК команды, заполнить ФИО и группу.',19)
prs.save(DOC/'PRESENTATION.pptx')
# Convert pptx to PDF using LibreOffice
subprocess.run(['libreoffice','--headless','--convert-to','pdf','--outdir',str(DOC),str(DOC/'PRESENTATION.pptx')],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
print('Созданы REPORT.docx, PRESENTATION.pptx и PRESENTATION.pdf')
