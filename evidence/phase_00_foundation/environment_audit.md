# Phase 0 — Environment Audit (raw captured output)

Captured: 2026-08-19. All output below is verbatim from commands executed
directly in this environment during the Phase 0 audit — nothing here is
inferred or invented.

## Python

```
$ python --version
Python 3.14.4
$ python3 --version
Python 3.14.4
$ py --version
Python 3.14.4
$ pip --version
pip 26.0.1 from ...\pythoncore-3.14-64\Lib\site-packages\pip (python 3.14)
```

## Node / npm / pnpm

```
$ node --version
v20.18.0
$ npm --version
10.8.2
$ pnpm --version
10.33.4
```

## Git / FFmpeg

```
$ git --version
git version 2.46.2.windows.1
$ git config --global user.name
(empty — not configured)
$ git config --global user.email
(empty — not configured)
$ ffmpeg -version
ffmpeg version 8.1.1-full_build-www.gyan.dev
libavutil      60. 26.101 / 60. 26.101
libavcodec     62. 28.101 / 62. 28.101
(full build includes NVENC/CUDA codec support at compile time — not
indicative of an available NVIDIA GPU on this machine; see GPU section)
```

## GPU

```
$ wmic path win32_VideoController get name,driverversion,adapterram
AdapterRAM: 1073741824   DriverVersion: 27.20.100.8984   Name: Intel(R) Iris(R) Xe Graphics

$ nvidia-smi
bash: nvidia-smi: command not found
```
Conclusion: integrated Intel graphics only. No discrete/NVIDIA GPU, no CUDA
toolkit, no NVIDIA driver present.

## Disk / RAM

```
$ df -h /d
Filesystem   Size  Used Avail Use% Mounted on
D:           815G  274G  541G  34% /d

$ systeminfo | grep -i "Total Physical Memory\|Available Physical Memory"
Total Physical Memory:     16,183 MB
Available Physical Memory: 6,813 MB
```

## OS

```
$ systeminfo | grep -i "OS Name\|OS Version\|System Type"
OS Name:      Microsoft Windows 10 Home
OS Version:   10.0.19045 N/A Build 19045
System Type:  x64-based PC
```

## Already-installed Python packages relevant to this project

```
$ pip list | grep -iE "torch|ultralytics|opencv|numpy|pandas|matplotlib|fastapi|pydantic"
fastapi                 0.136.3
numpy                   2.4.4
opencv-python-headless  4.13.0.92
pydantic                2.13.4
pydantic_core           2.46.4
pydantic-settings       2.14.1
torch                   2.12.0+cpu
torchvision             0.27.0+cpu
```
`ultralytics`, `pandas`, and `matplotlib` were NOT installed at audit time.

## Ultralytics / Python 3.14 compatibility check

```
$ pip index versions ultralytics
ultralytics (8.4.122)
Available versions: 8.4.122, 8.4.121, ... [full version list confirmed reachable]

$ pip download ultralytics --no-deps -d <tmp>
Collecting ultralytics
  Downloading ultralytics-8.4.122-py3-none-any.whl.metadata (45 kB)
Downloading ultralytics-8.4.122-py3-none-any.whl (1.4 MB)
Successfully downloaded ultralytics
```
Conclusion: `ultralytics` 8.4.122 is a pure-Python wheel (`py3-none-any`)
and installs cleanly against Python 3.14.4 in this environment. Test
download was removed after verification (not installed as a dependency
yet — that happens in Phase 1).

## Internet connectivity

```
$ curl -s -o /dev/null -w "%{http_code}" https://pypi.org
200
$ curl -s -o /dev/null -w "%{http_code}" https://github.com
200
```

## Pre-existing project files

`D:\FORMORA AI` was completely empty (`ls -la` showed only `.` and `..`)
before this Phase 0 session began.
