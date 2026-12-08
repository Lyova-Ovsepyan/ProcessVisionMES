#pragma once
#include "database.h"
#include <QVector>
#include <QMap>
#include <QJsonObject>
struct Forecast { QVector<double> values; double sigma=0; bool valid=false; int crossingMinute=0; QString direction; };
class Analytics {
public:
 static QVector<Summary> parallelSummary(const QVector<Tag>&,const QVector<QVector<Point>>&,int);
 static Summary parallelAggregate(const QVector<Summary>&,int);
 static QVector<Forecast> parallelForecast(const QVector<Tag>&,const QVector<QVector<Point>>&,int);
 static Forecast forecast(const QString&,const QVector<Point>&,double,double);
 static bool loadModel(const QString&); static QMap<QString,QJsonObject> models;
};
