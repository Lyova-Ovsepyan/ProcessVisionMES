#include "mainwindow.h"
#include "analytics.h"
#include <QCoreApplication>
#include <QAbstractItemView>
#include <QHeaderView>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QPushButton>
#include <QComboBox>
#include <QDateTime>
#include <QFileDialog>
#include <QFile>
#include <QTextStream>
#include <QMessageBox>
#include <QPainter>
#include <QDir>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QChart>
#include <QLineSeries>
#include <QScatterSeries>
#include <QValueAxis>

MainWindow::MainWindow(QWidget *parent):QMainWindow(parent){
    setWindowTitle("ProcessVision MES | мониторинг и прогноз");resize(1250,850);auto central=new QWidget;auto root=new QVBoxLayout(central);
    auto controls=new QHBoxLayout;tagList=new QListWidget;tagList->setMaximumHeight(100);tagList->setSelectionMode(QAbstractItemView::ExtendedSelection);
    threadsBox=new QComboBox;for(int n:{1,2,4,8})threadsBox->addItem(QString::number(n),n);
    fromEdit=new QDateTimeEdit(QDateTime::currentDateTime().addDays(-1));toEdit=new QDateTimeEdit(QDateTime::currentDateTime());fromEdit->setCalendarPopup(true);toEdit->setCalendarPopup(true);fromEdit->setDisplayFormat("dd.MM.yyyy HH:mm");toEdit->setDisplayFormat("dd.MM.yyyy HH:mm");
    auto refreshButton=new QPushButton("Обновить");auto exportButton=new QPushButton("Экспорт CSV");controls->addWidget(new QLabel("С:"));controls->addWidget(fromEdit);controls->addWidget(new QLabel("По:"));controls->addWidget(toEdit);controls->addWidget(new QLabel("Потоки:"));controls->addWidget(threadsBox);controls->addWidget(refreshButton);controls->addWidget(exportButton);
    root->addLayout(controls);root->addWidget(new QLabel("Теги (можно выбрать несколько через Ctrl/Shift):"));root->addWidget(tagList);
    status=new QLabel("Подключение к SQLite…");chartView=new QChartView;chartView->setRenderHint(QPainter::Antialiasing);summaryTable=new QTableWidget(0,5);summaryTable->setHorizontalHeaderLabels({"Тег","Выходы","Макс. отклонение","Вне нормы, мин","MAE / RMSE"});summaryTable->horizontalHeader()->setStretchLastSection(true);forecastLabel=new QLabel;forecastLabel->setWordWrap(true);metricsLabel=new QLabel;root->addWidget(status);root->addWidget(chartView,1);root->addWidget(summaryTable);root->addWidget(forecastLabel);root->addWidget(metricsLabel);setCentralWidget(central);
    connect(refreshButton,&QPushButton::clicked,this,&MainWindow::refresh);connect(exportButton,&QPushButton::clicked,this,&MainWindow::exportCsv);connect(threadsBox,qOverload<int>(&QComboBox::currentIndexChanged),this,&MainWindow::refresh);connect(tagList,&QListWidget::itemSelectionChanged,this,&MainWindow::refresh);connect(fromEdit,&QDateTimeEdit::dateTimeChanged,this,&MainWindow::refresh);connect(toEdit,&QDateTimeEdit::dateTimeChanged,this,&MainWindow::refresh);
    QString err;if(!database.open(&err)){status->setText("Ошибка БД: "+err+". Запустите python python/generate_data.py");return;}allTags=database.tags();for(const auto&t:allTags){auto *it=new QListWidgetItem(t.name+" ("+t.code+")",tagList);it->setData(Qt::UserRole,t.id);it->setSelected(true);}if(!Analytics::loadModel(modelPath()))status->setText("SQLite подключена, но models.json не найден — запустите train_model.py");else status->setText(QString("SQLite подключена. Тегов: %1").arg(allTags.size()));refresh();
}

QString MainWindow::stamp(const QDateTime&dt)const{return dt.toUTC().toString(Qt::ISODate);}

QString MainWindow::modelPath()const{QDir a(QCoreApplication::applicationDirPath());QStringList p={a.filePath("../data/models.json"),a.filePath("../../data/models.json"),a.filePath("data/models.json"),QDir::current().filePath("data/models.json"),QDir::current().filePath("../data/models.json")};for(auto x:p)if(QFileInfo::exists(x))return x;return p.first();}

void MainWindow::refresh(){
    QVector<Tag> chosen;for(auto *it:tagList->selectedItems())for(const auto&t:allTags)if(t.id==it->data(Qt::UserRole).toInt())chosen.push_back(t);if(chosen.isEmpty())return;if(fromEdit->dateTime()>toEdit->dateTime()){status->setText("Начало интервала позже окончания.");return;}
    QVector<QVector<Point>> series;for(const auto&t:chosen)series.push_back(database.points(t.id,stamp(fromEdit->dateTime()),stamp(toEdit->dateTime())));
    int n=threadsBox->currentData().toInt();auto summaries=Analytics::parallelSummary(chosen,series,n);auto forecasts=Analytics::parallelForecast(chosen,series,n);auto aggregate=Analytics::parallelAggregate(summaries,n);
    auto chart=new QChart;chart->setTitle("Исторические измерения, нормативы и прогноз");double ymin=1e100,ymax=-1e100;int maxX=1;QStringList alerts;summaryTable->setRowCount(chosen.size());
    QFile mf(modelPath());QJsonObject metricsRoot;if(mf.open(QIODevice::ReadOnly))metricsRoot=QJsonDocument::fromJson(mf.readAll()).object().value("metrics").toObject();
    for(int i=0;i<chosen.size();++i){
        const auto&t=chosen[i];const auto&pts=series[i];
        auto *actual=new QLineSeries;actual->setName(t.code+" — факт");
        auto *violations=new QScatterSeries;violations->setName(t.code+" — выход за норму");violations->setMarkerSize(10.0);violations->setColor(QColor(235,65,75));
        
        for(int j=0;j<pts.size();++j){
            actual->append(j,pts[j].value);
            if(pts[j].value<t.low||pts[j].value>t.high)violations->append(j,pts[j].value);
            ymin=qMin(ymin,pts[j].value);ymax=qMax(ymax,pts[j].value);
        }
        if(!pts.isEmpty()){
            chart->addSeries(actual);
            if(!violations->points().isEmpty())chart->addSeries(violations);
            maxX=qMax(maxX,pts.size()+15);
        }
        
        for(int bound=0;bound<2;++bound){
            auto *line=new QLineSeries;line->setName(t.code+(bound?" — нижняя норма":" — верхняя норма"));
            double v=bound?t.low:t.high;line->append(0,v);line->append(qMax(1,pts.size()+15),v);
            chart->addSeries(line);ymin=qMin(ymin,v);ymax=qMax(ymax,v);
        }
        
        const auto&f=forecasts[i];
        if(f.valid&&!pts.isEmpty()){
            auto *pred=new QLineSeries;pred->setName(t.code+" — прогноз");
            pred->append(pts.size()-1,pts.last().value);
            for(int k=0;k<f.values.size();++k)pred->append(pts.size()+k,f.values[k]);
            chart->addSeries(pred);
            
            auto *hi=new QLineSeries;auto *lo=new QLineSeries;
            hi->setName(t.code+" — прогноз +1.96σ");lo->setName(t.code+" — прогноз -1.96σ");
            
            // ИСПРАВЛЕНИЕ БАГА: Начинаем полосы доверия от последней реальной точки, 
            // чтобы график не рисовал линии от левого края к правому.
            hi->append(pts.size()-1, pts.last().value + 1.96*f.sigma);
            lo->append(pts.size()-1, pts.last().value - 1.96*f.sigma);
            
            for(int k=0;k<f.values.size();++k){
                hi->append(pts.size()+k,f.values[k]+1.96*f.sigma);
                lo->append(pts.size()+k,f.values[k]-1.96*f.sigma);
            }
            chart->addSeries(hi);chart->addSeries(lo);
            
            if(f.crossingMinute)alerts<<QString("%1: ожидается выход %2 через %3 мин (%4)").arg(t.code,f.direction).arg(f.crossingMinute).arg(f.values[f.crossingMinute-1],0,'f',2);
        }
        
        auto met=metricsRoot.value(t.code).toObject();
        QString metricText=met.isEmpty()?"нет данных":QString("%1 / %2").arg(met.value("MAE").toDouble(),0,'f',3).arg(met.value("RMSE").toDouble(),0,'f',3);
        auto s=summaries[i];QStringList cells={t.code,QString::number(s.episodes),QString::number(s.maxDeviation,'f',3),QString::number(s.minutesOutside,'f',1),metricText};
        for(int c=0;c<cells.size();++c)summaryTable->setItem(i,c,new QTableWidgetItem(cells[c]));
    }
    
    auto ax=new QValueAxis;ax->setTitleText("Отсчёты (шаг данных)");ax->setRange(0,maxX);
    auto ay=new QValueAxis;ay->setTitleText("Значение параметра");
    if(ymin>ymax){ymin=0;ymax=1;}double pad=qMax(0.01,(ymax-ymin)*0.12);ay->setRange(ymin-pad,ymax+pad);
    chart->addAxis(ax,Qt::AlignBottom);chart->addAxis(ay,Qt::AlignLeft);
    for(auto*s:chart->series()){s->attachAxis(ax);s->attachAxis(ay);}
    chartView->setChart(chart);
    
    forecastLabel->setText(alerts.isEmpty()?"Предупреждения: прогнозируемого пересечения порогов на горизонте 15 минут нет.":"ПРЕДУПРЕЖДЕНИЯ: "+alerts.join("; "));
    status->setText(QString("Выбрано тегов: %1 | OpenMP: %2 поток(ов) | суммарно эпизодов: %3 | вне нормы: %4 мин").arg(chosen.size()).arg(n).arg(aggregate.episodes).arg(aggregate.minutesOutside,0,'f',1));
    metricsLabel->setText("MAE/RMSE — временная тестовая выборка (последние 20% ряда); прогнозная полоса ±1.96σ.");
}

void MainWindow::exportCsv(){
    QVector<Tag> chosen;
    for(auto *it:tagList->selectedItems())for(const auto&t:allTags)if(t.id==it->data(Qt::UserRole).toInt())chosen.push_back(t);
    if(chosen.isEmpty())return;
    QString file=QFileDialog::getSaveFileName(this,"Сохранить сводку","ProcessVision_summary.csv","CSV (*.csv)");
    if(file.isEmpty())return;
    QFile f(file);
    if(!f.open(QIODevice::WriteOnly|QIODevice::Text)) {QMessageBox::warning(this,"Ошибка","Не удалось записать CSV");return;}
    QTextStream out(&f);
    out<<"tag,episodes,max_deviation,minutes_outside,unit\n";
    
    // Используем OpenMP и для экспорта, чтобы ускорить выгрузку сводок
    QVector<QVector<Point>> series;
    for(const auto&t:chosen)series.push_back(database.points(t.id,stamp(fromEdit->dateTime()),stamp(toEdit->dateTime())));
    int n=threadsBox->currentData().toInt();
    auto summaries=Analytics::parallelSummary(chosen,series,n);

    for(int i=0; i<chosen.size(); ++i){
        const auto&t=chosen[i];
        const auto&s=summaries[i];
        out<<t.code<<","<<s.episodes<<","<<QString::number(s.maxDeviation,'f',4)<<","<<QString::number(s.minutesOutside,'f',2)<<",\""<<t.unit<<"\"\n";
    }
    QMessageBox::information(this,"Экспорт","Сводка выбранных тегов сохранена.");
}