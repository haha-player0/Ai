"""Explicit evaluation of one untouched respondent holdout, never called by the UI."""
from pathlib import Path
import argparse
import deepfocus as df

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('task',choices=list(df.LABELS))
    task=parser.parse_args().task
    df.train(task,folder=Path('private'),out=Path('private/evaluation'),final_test=True)
