"""Компиляция и запуск OpenMP benchmark (GCC/Clang)."""
import platform,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1];exe=root/("benchmark_openmp.exe" if platform.system()=="Windows" else "benchmark_openmp")
compiler="g++"
subprocess.run([compiler,"-O2","-std=c++17","-fopenmp",str(root/"src"/"benchmark.cpp"),"-o",str(exe)],check=True)
subprocess.run([str(exe)],check=True,cwd=root)
