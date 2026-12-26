"""Blood のキャッシュを、試験のあとに残さないための道具。

Blood はワークスペースのフォルダーごとに約 80 MB を残し、`blood cache prune` でも消えない。試験はフォルダーを 100 以上作るので、
ふだんとは別の場所 (`BLOOD_CACHE_DIR`) を使い、組み立てが済むたびに、そのフォルダーの分を消す。
"""
import atexit
import json
import os
import shutil
import tempfile
from pathlib import Path


def own():
    """`BLOOD_CACHE_DIR` がまだ無ければ、終わったら消える場所にする。チェックアウトの中には置けない。"""
    if 'BLOOD_CACHE_DIR' not in os.environ:
        os.environ['BLOOD_CACHE_DIR'] = tempfile.mkdtemp(prefix='wit-bind-cache-')
        atexit.register(shutil.rmtree, os.environ['BLOOD_CACHE_DIR'], ignore_errors=True)


def forget(work):
    """フォルダー `work` の分を消す。"""
    for origin in Path(os.environ['BLOOD_CACHE_DIR']).glob('v1/ws/*/origin'):
        try:
            if json.loads(origin.read_text())['physical_path'] == str(work):
                shutil.rmtree(origin.parent)
        except (OSError, ValueError, KeyError):
            pass  # ほかの組み立てが作っている途中か、消したところ
