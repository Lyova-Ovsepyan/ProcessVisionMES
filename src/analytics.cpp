#include "analytics.h"
#include <QJsonDocument>
#include <QJsonArray>
#include <QFile>
#include <omp.h>
#include <QDateTime>
QMap<QString,QJsonObject> Analytics::models;
bool Analytics::loadModel(const QString &file){QFile f(file);if(!f.open(QIODevice::ReadOnly))return false;auto root=QJsonDocument::fromJson(f.readAll()).object();auto m=root.value("models").toObject();for(auto it=m.begin();it!=m.end();++it)models[it.key()]=it.value().toObject();return !models.isEmpty();}
QVector<Summary> Analytics::parallelSummary(const QVector<Tag>&tags,const QVector<QVector<Point>>&series,int threads){
 QVector<Summary> result(tags.size());
 #pragma omp parallel for num_threads(threads) schedule(static)
 for(int i=0;i<tags.size();++i){bool was=false;for(int j=0;j<series[i].size();++j){const auto &p=series[i][j];bool bad=p.value<tags[i].low||p.value>tags[i].high;if(bad&&!was)++result[i].episodes;was=bad;if(bad){result[i].maxDeviation=qMax(result[i].maxDeviation,p.value>tags[i].high?p.value-tags[i].high:tags[i].low-p.value);if(j+1<series[i].size()){auto a=QDateTime::fromString(p.ts,Qt::ISODate),b=QDateTime::fromString(series[i][j+1].ts,Qt::ISODate);result[i].minutesOutside+=qMax<qint64>(0,a.secsTo(b))/60.0;}else if(j>0){auto a=QDateTime::fromString(series[i][j-1].ts,Qt::ISODate),b=QDateTime::fromString(p.ts,Qt::ISODate);result[i].minutesOutside+=qMax<qint64>(0,a.secsTo(b))/60.0;}}}}
 return result;
}

Summary Analytics::parallelAggregate(const QVector<Summary>&items,int threads){
 double episodes=0,minutes=0,maxDev=0;
 #pragma omp parallel for num_threads(threads) reduction(+:episodes,minutes) reduction(max:maxDev) schedule(static)
 for(int i=0;i<items.size();++i){episodes+=items[i].episodes;minutes+=items[i].minutesOutside;maxDev=qMax(maxDev,items[i].maxDeviation);}
 return {static_cast<int>(episodes),maxDev,minutes};
}
Forecast Analytics::forecast(const QString&code,const QVector<Point>&points,double low,double high){
 Forecast f;if(points.size()<5||!models.contains(code))return f;auto m=models.value(code);auto w=m.value("weights").toArray();if(w.size()!=5)return f;
 double target=m.value("bias").toDouble();for(int i=0;i<5;++i)target+=w[i].toDouble()*points[points.size()-1-i].value;
 f.sigma=m.value("sigma").toDouble();f.valid=true;double start=points.last().value;
 // Линейная интерполяция от последнего факта к Ridge-оценке через 15 минут.
 for(int minute=1;minute<=15;++minute){double y=start+(target-start)*minute/15.0;f.values.push_back(y);if(!f.crossingMinute&&((y<low)||(y>high))){f.crossingMinute=minute;f.direction=y>high?"выше верхней":"ниже нижней";}}
 return f;
}
QVector<Forecast> Analytics::parallelForecast(const QVector<Tag>&tags,const QVector<QVector<Point>>&series,int threads){
 QVector<Forecast> out(tags.size());
 #pragma omp parallel for num_threads(threads) schedule(static)
 for(int i=0;i<tags.size();++i)out[i]=forecast(tags[i].code,series[i],tags[i].low,tags[i].high);
 return out;
}
