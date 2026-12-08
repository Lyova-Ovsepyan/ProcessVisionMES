"""Обучение Ridge по пяти лагам с честным временным train/test-разделением."""
import json, sqlite3
from pathlib import Path
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
ROOT=Path(__file__).resolve().parents[1];DB=ROOT/"data"/"process.db";OUT=ROOT/"data"/"models.json"
LAGS=5;HORIZON=15

def main():
    with sqlite3.connect(DB) as con:
        tags=con.execute("SELECT id,code FROM tags ORDER BY id").fetchall()
        models,metrics={},{}
        for tag_id,code in tags:
            vals=np.asarray([r[0] for r in con.execute("SELECT value FROM measurements WHERE tag_id=? ORDER BY ts",(tag_id,))],dtype=float)
            X=[];y=[];target_indices=[]
            for i in range(LAGS-1,len(vals)-HORIZON):
                X.append(vals[i-LAGS+1:i+1][::-1]);y.append(vals[i+HORIZON]);target_indices.append(i+HORIZON)
            X=np.asarray(X);y=np.asarray(y);target_indices=np.asarray(target_indices)
            cutoff=int(len(vals)*0.8);train=target_indices<cutoff;test=target_indices>=cutoff
            if train.sum()<10 or test.sum()<2: raise RuntimeError(f"Недостаточно данных для {code}")
            model=Ridge(alpha=1.0).fit(X[train],y[train]);pred=model.predict(X[test]);truth=y[test]
            err=truth-pred;mae=float(mean_absolute_error(truth,pred));rmse=float(np.sqrt(mean_squared_error(truth,pred)));sigma=float(np.std(err,ddof=1))
            models[code]={"weights":model.coef_.tolist(),"bias":float(model.intercept_),"sigma":sigma,"horizon_minutes":HORIZON,"lags":LAGS}
            metrics[code]={"MAE":mae,"RMSE":rmse,"train_samples":int(train.sum()),"test_samples":int(test.sum()),"test_start_index":cutoff}
    OUT.write_text(json.dumps({"models":models,"metrics":metrics,"method":"Ridge","lags":LAGS,"horizon_minutes":HORIZON},ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Модели и метрики записаны: {OUT}")
    for c,m in metrics.items():print(f"{c}: MAE={m['MAE']:.4f}, RMSE={m['RMSE']:.4f}, train={m['train_samples']}, test={m['test_samples']}")
if __name__=="__main__":main()
