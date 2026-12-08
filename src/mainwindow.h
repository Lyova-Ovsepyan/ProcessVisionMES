#pragma once
#include <QMainWindow>
#include <QListWidget>
#include <QComboBox>
#include <QDateTimeEdit>
#include <QDateTime>
#include <QLabel>
#include <QTableWidget>
#include <QChartView>
#include "database.h"

class MainWindow:public QMainWindow{
 Q_OBJECT
public: explicit MainWindow(QWidget *parent=nullptr);
private slots:void refresh();void exportCsv();
private:Database database;QVector<Tag> allTags;QListWidget *tagList;QComboBox *threadsBox;QDateTimeEdit *fromEdit,*toEdit;QLabel *status,*forecastLabel,*metricsLabel;QTableWidget *summaryTable;QChartView *chartView;QString stamp(const QDateTime&)const;QString modelPath()const;
};