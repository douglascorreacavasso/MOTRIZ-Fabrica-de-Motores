# Adaptadores candidatos — Windows x64
Python 3.12 x64, PowerShell na raiz. Nenhum hardware. Não homologado.
## Núcleo e métrica epsilon
~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install "scipy==1.17.0" "numpy==2.3.5"
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test*.py" -v
.\.venv\Scripts\python.exe run.py
~~~
Sem SciPy, epsilon/fechamento ficam indeterminados.
## MuJoCo
~~~powershell
py -3.12 -m venv .venv-mujoco
.\.venv-mujoco\Scripts\python.exe -m pip install --upgrade pip
.\.venv-mujoco\Scripts\python.exe -m pip install "mujoco==3.3.5"
.\.venv-mujoco\Scripts\python.exe adapters\mujoco_probe.py
.\.venv-mujoco\Scripts\python.exe adapters\mujoco_hand.py
.\.venv-mujoco\Scripts\python.exe -m pip freeze > mujoco-lock-local.txt
~~~
Probe de queda e mão MJCF 15 juntas, contatos via mj_contactForce. Só XML validado localmente, dependência ausente. Não integrado à bancada principal.
## LeRobot
~~~powershell
py -3.12 -m venv .venv-lerobot
.\.venv-lerobot\Scripts\python.exe -m pip install --upgrade pip
.\.venv-lerobot\Scripts\python.exe -m pip install "lerobot[dataset]==0.7.1"
.\.venv-lerobot\Scripts\python.exe -c "from lerobot.datasets import LeRobotDataset; print('Import OK')"
.\.venv-lerobot\Scripts\python.exe adapters\lerobot_routes.py --help
.\.venv-lerobot\Scripts\python.exe -m pip freeze > lerobot-lock-local.txt
~~~
Exemplo ilustrativo, substitua dataset e campo reais:
~~~powershell
.\.venv-lerobot\Scripts\python.exe adapters\lerobot_routes.py --root "C:\dados\meu_dataset" --repo-id "usuario/meu_dataset" --field "observation.state" --indices 0 1 2 --samples 0 10 20 --output "rota.json" --confirm-xyz-metres-praxis-frame
~~~
Somente pontos cartesianos XYZ em metros, no referencial PRÁXIS, fase transporte de um episódio; observation.state frequentemente contém ângulos, não use automaticamente. Até oito pontos. Dataset local, modo offline, sem treinamento. Importe JSON e valide antes de salvar. Conversão sintética testada, leitura com LeRobot real pendente. Python 3.12 requerido nesta versão; FFmpeg/TorchCodec e dependências Windows podem exigir ajustes, WSL2 alternativa a validar. Pins não são lock transitivo.
Referências: https://pypi.org/project/mujoco/3.3.5/ ; https://mujoco.readthedocs.io/en/3.3.5/python.html ; https://pypi.org/project/lerobot/0.7.1/ ; https://huggingface.co/docs/lerobot/installation ; https://huggingface.co/docs/lerobot/en/api/datasets .
