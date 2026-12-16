"""Reproduce aggregate continuation audit from the CC0 Cant Stop main CSV."""
import sys
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.metrics import confusion_matrix, f1_score

def audit(path):
    data=pd.read_csv(path,usecols=['Participant_ID','Intervention_Type','Responsiveness'])
    data=data[data.groupby('Participant_ID').Intervention_Type.transform('nunique')==3]
    popup=data[data.Intervention_Type=='Pop-Up']
    seconds=popup.Responsiveness.to_numpy()
    assert np.isfinite(seconds).all() and min(seconds)>=0
    target=seconds>=120
    # Leave at least 90 seconds before the outcome. Never use final time as a live input.
    def select(train):
        return max([5,10,15,20,25,30],key=lambda s:f1_score(target[train],seconds[train]>=s))
    predicted=np.zeros(len(target),dtype=bool)
    folds=[]
    for train,test in GroupKFold(5).split(seconds,groups=popup.Participant_ID):
        choice=select(train)
        folds.append(choice)
        predicted[test]=seconds[test]>=choice
    print('Participants / events / pop-ups:',data.Participant_ID.nunique(),len(data),len(target))
    print('Fold delays:',folds,'Final delay:',select(np.arange(len(target))))
    print('Rows actual, columns predicted (closed before 120s, continued):')
    print(confusion_matrix(target,predicted))
    print('F1:',f1_score(target,predicted))
    print('Positive rate among flagged:',target[predicted].mean())
    return folds

if __name__=='__main__': audit(sys.argv[1])
