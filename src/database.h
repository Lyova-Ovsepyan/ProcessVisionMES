#pragma once
#include <QSqlDatabase>
#include <QVector>
#include <QString>
struct Tag { int id=0; QString code,name,unit; double low=0,high=0,nominal=0; };
struct Point { QString ts; double value=0; };
struct Summary { int episodes=0; double maxDeviation=0; double minutesOutside=0; };
class Database {
public:
 bool open(QString *error=nullptr); QVector<Tag> tags() const;
 QVector<Point> points(int tagId,const QString &from,const QString &to) const;
 Summary summary(int tagId,const QString &from,const QString &to,double low,double high) const;
 QString path() const;
private: QSqlDatabase db;
};
