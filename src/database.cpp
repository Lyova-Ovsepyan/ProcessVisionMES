#include "database.h"
#include <QCoreApplication>
#include <QDir>
#include <QFileInfo>
#include <QSqlQuery>
#include <QSqlError>
#include <QDateTime>
#include <QVariant>

QString Database::path() const {
 const QDir app(QCoreApplication::applicationDirPath()), cwd(QDir::currentPath());
 const QStringList paths={app.filePath("../data/process.db"),app.filePath("../../data/process.db"),app.filePath("data/process.db"),cwd.filePath("data/process.db"),cwd.filePath("../data/process.db")};
 for(const auto &p:paths) if(QFileInfo::exists(p)) return QDir::cleanPath(p);
 return QDir::cleanPath(paths.last());
}
bool Database::open(QString *error) {
 const QString connection="processvision_sqlite";
 if(QSqlDatabase::contains(connection)) db=QSqlDatabase::database(connection);
 else db=QSqlDatabase::addDatabase("QSQLITE",connection);
 db.setDatabaseName(path());
 if(!db.open()){if(error)*error=db.lastError().text();return false;}
 QSqlQuery q(db); q.exec("PRAGMA foreign_keys=ON"); return true;
}
QVector<Tag> Database::tags() const {
 QVector<Tag> out; QSqlQuery q(db);
 q.exec("SELECT t.id,t.code,t.name,t.unit,t.nominal,n.low,n.high FROM tags t JOIN thresholds n ON n.tag_id=t.id ORDER BY t.id");
 while(q.next()) out.push_back({q.value(0).toInt(),q.value(1).toString(),q.value(2).toString(),q.value(3).toString(),q.value(5).toDouble(),q.value(6).toDouble(),q.value(4).toDouble()});
 return out;
}
QVector<Point> Database::points(int id,const QString &from,const QString &to) const {
 QVector<Point> out; QSqlQuery q(db); q.prepare("SELECT ts,value FROM measurements WHERE tag_id=? AND ts>=? AND ts<=? ORDER BY ts");
 q.addBindValue(id);q.addBindValue(from);q.addBindValue(to); if(q.exec()) while(q.next()) out.push_back({q.value(0).toString(),q.value(1).toDouble()}); return out;
}
Summary Database::summary(int id,const QString &from,const QString &to,double low,double high) const {
 Summary s; const auto data=points(id,from,to); bool outside=false;
 for(int i=0;i<data.size();++i){const bool bad=data[i].value<low||data[i].value>high;if(bad&&!outside)++s.episodes;outside=bad;
  if(bad){s.maxDeviation=qMax(s.maxDeviation,data[i].value>high?data[i].value-high:low-data[i].value);
   // Длительность оценивается по фактическому интервалу до следующей точки.
   if(i+1<data.size()){auto a=QDateTime::fromString(data[i].ts,Qt::ISODate),b=QDateTime::fromString(data[i+1].ts,Qt::ISODate);s.minutesOutside+=qMax<qint64>(0,a.secsTo(b))/60.0;}
   else if(i>0){auto a=QDateTime::fromString(data[i-1].ts,Qt::ISODate),b=QDateTime::fromString(data[i].ts,Qt::ISODate);s.minutesOutside+=qMax<qint64>(0,a.secsTo(b))/60.0;}
  }
 }
 return s;
}
