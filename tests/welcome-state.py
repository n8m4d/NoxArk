from pathlib import Path
from tempfile import TemporaryDirectory
import os
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'config'))
import welcome_state as state
with TemporaryDirectory() as t:
    os.environ['XDG_STATE_HOME']=t
    path=state.preference_path()
    assert not state.hidden() and not path.exists()
    path.parent.mkdir(mode=0o700)
    (path.parent/'welcome-seen-v1').touch()
    assert not state.hidden(), "Legacy seen marker is not an opt-out"
    state.set_hidden(True)
    assert state.hidden() and path.stat().st_mode & 0o777==0o600
    state.set_hidden(True)
    assert state.hidden()
    state.set_hidden(False)
    assert not state.hidden() and not path.exists()
    # Never overwrite or follow an unexpected symbolic link or foreign state.
    target=Path(t)/'personal';target.write_text('personal')
    path.symlink_to(target)
    assert not state.hidden()
    try:state.set_hidden(True)
    except OSError:pass
    else:raise AssertionError("Unsafe preference accepted")
    assert target.read_text()=='personal' and path.is_symlink()
    path.unlink()
    path.write_text('unexpected')
    try:state.set_hidden(False)
    except OSError:pass
    else:raise AssertionError("Unknown preference removed")
    assert path.read_text()=='unexpected'
    path.unlink()
    path.parent.chmod(0o777)
    try:state.set_hidden(True)
    except OSError:pass
    else:raise AssertionError("Insecure state directory accepted")
print("OK · default visible, legacy marker ignored, opt-out, re-enable, permissions and safe failure")
