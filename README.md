# ProcessVision MES — вариант 1

Учебный настольный MES-модуль на C++17 / Qt 6 Widgets. Проект сохранён на основе исходного архива и доработан: многовыбор тегов, отдельная таблица нормативов, временная оценка Ridge, прогноз на 15 минут, предупреждение о прогнозируемом пересечении порога, CSV и три OpenMP-области.

## Состав
- `src/` — Qt-приложение, SQLite-доступ, аналитика и benchmark OpenMP.
- `python/generate_data.py` — создаёт синтетические данные с шумом, колебаниями, трендом и аварийными выбросами; после генерации автоматически запускает обучение.
- `python/train_model.py` — отдельная Ridge-модель на тег, 5 лагов, горизонт 15 минут, хронологическое разделение по времени.
- `data/process.db` — SQLite; `tags`, `thresholds`, `measurements`.
- `data/models.json` — веса и MAE/RMSE тестовой части.
- `docs/` — отчёт, презентация, заметки к защите.

## Зависимости
- CMake 3.21+;
- C++17-компилятор с OpenMP (Windows: Visual Studio 2022 с `/openmp` или MinGW-w64 GCC; Linux: GCC);
- Qt 6 с модулями Widgets, Sql (SQLite driver), Charts;
- Python 3.10+; пакеты из `python/requirements.txt` (`numpy`, `scikit-learn`).

## Windows + Qt Creator
1. Установите Qt 6 через Qt Online Installer, отметьте Qt Widgets, Qt SQL, Qt Charts и комплект компилятора (MSVC 2022 либо MinGW, соответствующий Qt).
2. Установите CMake и Python 3.10+; при необходимости добавьте их в PATH.
3. В PowerShell из корня проекта:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r python\requirements.txt
python python\generate_data.py
```

Генератор создаёт/пересоздаёт `data/process.db`, затем автоматически обучает модели и обновляет `data/models.json`.
4. Откройте `CMakeLists.txt` в Qt Creator. Выберите Qt 6 kit с поддержкой OpenMP, конфигурацию Release и нажмите Configure/Build. Альтернатива:

```powershell
cmake -S . -B build -DCMAKE_PREFIX_PATH="C:\Qt\6.x.x\msvc2022_64"
cmake --build build --config Release
```

5. Запустите `ProcessVisionMES.exe` из каталога сборки. CMake копирует `data/` рядом с приложением. Если используется нестандартная конфигурация, запускайте из корня проекта.
6. Выделите один или несколько тегов (Ctrl/Shift), задайте даты и число потоков, нажмите «Обновить». «Экспорт CSV» сохраняет сводку по всем выделенным тегам.

## Linux
Для Debian/Ubuntu установите Qt 6 Widgets/Charts/SQL, SQLite plugin, CMake, GCC с OpenMP. Затем:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r python/requirements.txt
python python/generate_data.py
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
./build/ProcessVisionMES
```

## OpenMP и benchmark
В приложении OpenMP применяется для: (1) статистики независимых тегов; (2) параллельного агрегирования сводок при каждом изменении интервала; (3) инференса Ridge по выбранным тегам. Число потоков задаётся в интерфейсе: 1/2/4/8.

Реальное измерение на текущем компьютере:

```powershell
cmake --build build --config Release --target OpenMPBenchmark
.\build\Release\OpenMPBenchmark.exe
```

Или GCC:

```bash
python python/benchmark.py
```

Benchmark измеряет один и тот же вычислительный цикл для 1, 2, 4 и 8 потоков; ускорение `S(p)=T(1)/T(p)`. Результат зависит от CPU, компилятора, фоновой нагрузки и виртуализации. Сохраните вывод своего компьютера в `docs/OPENMP_MEASUREMENTS.txt` и замените таблицы в отчёте/слайдах перед защитой.

## Модель и интерпретация
Для каждого тега Ridge получает пять последних измерений и оценивает значение через 15 минут. Обучающие цели находятся строго до временной точки 80%; тестовые цели — начиная с неё. MAE/RMSE и σ считаются только по тестовой части. C++ строит на графике линейный путь от последнего измерения к оценке Ridge на горизонте 15 минут; это наглядная интерполяция траектории, а не 15 независимых прогнозов. Зона ±1.96σ — приближённая полоса ошибки. Предупреждение формируется при пересечении порога значениями этой прогнозной траектории.

Синтетический набор предназначен для учебной демонстрации, не для управления реальным производством.
