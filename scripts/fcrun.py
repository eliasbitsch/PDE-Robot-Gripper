# freecadcmd wrapper: runs the script in env FC_SCRIPT with sys.argv[0] set to it (like fc.sh exec)
import os
import sys

target = os.path.abspath(os.environ["FC_SCRIPT"])
sys.argv = [target] + os.environ.get("FC_ARGS", "").split()
os.chdir(os.path.dirname(target))
sys.path.insert(0, os.path.dirname(target))
exec(compile(open(target, encoding="utf-8").read(), target, "exec"), {"__name__": "__main__"})
