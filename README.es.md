# repo-xray en español

## Tu código tiene algo que decirte. Y no es bonito. 🔥

Un comando le pone a tu proyecto una nota de 0 a 100, te insulta por lo que encuentra y te explica cómo arreglarlo.

![repo-xray insultando un proyecto de ejemplo](docs/roast-es.png)

**Pruébalo sin instalar nada** (necesitas [uv](https://docs.astral.sh/uv/)). Este ejemplo usa datos inventados:

```bash
uvx --from https://github.com/misaglight04-ux/repo-xray/archive/refs/heads/main.zip repo-xray --demo --roast-es
```

**Ahora con tu proyecto.** Entra a su carpeta y ejecuta:

```bash
uvx --from https://github.com/misaglight04-ux/repo-xray/archive/refs/heads/main.zip repo-xray . --roast-es
```

- 🔑 Busca contraseñas y claves escritas en el código (las muestra tapadas)
- 🐘 Archivos gigantes, duplicados y vacíos
- 🧟 TODOs olvidados, prints de debug y código comentado
- 🔒 Corre en tu computadora: no cambia tu código ni lo sube a internet

¿Te dolió? Deja una ⭐ y publica tu nota en un [issue](https://github.com/misaglight04-ux/repo-xray/issues).

**[English guide](README.md)**

## Instalar paso a paso (sin uv)

Solo se hace una vez.

**1. Instala Python** (3.9 o más nuevo) desde [python.org/downloads](https://www.python.org/downloads/). En Windows, si el instalador muestra **Add python.exe to PATH**, marca esa casilla.

**2. Abre una terminal.** Es la ventana donde se escriben comandos.

- **Windows:** presiona la tecla Windows, escribe `powershell` y presiona Enter.
- **Mac:** presiona Cmd + Espacio, escribe `terminal` y presiona Enter.

**3. Copia esta línea, pégala en la terminal y presiona Enter.**

Windows:

```bash
python -m pip install --upgrade https://github.com/misaglight04-ux/repo-xray/archive/refs/heads/main.zip
```

Mac o Linux:

```bash
python3 -m pip install --upgrade https://github.com/misaglight04-ux/repo-xray/archive/refs/heads/main.zip
```

Para actualizarlo, ejecuta la misma línea otra vez.

Si ya tienes [Git](https://git-scm.com/downloads), también funciona este comando más corto:

```bash
python -m pip install git+https://github.com/misaglight04-ux/repo-xray.git
```

## Usar

**Mira primero un ejemplo.** Usa datos inventados:

```bash
repo-xray --demo
```

**Revisa tu proyecto.** Escribe `repo-xray` y un espacio, arrastra la carpeta de tu proyecto a la ventana de la terminal y presiona Enter. Se verá así:

```bash
repo-xray "C:\Users\tu-usuario\Desktop\mi-proyecto"
```

**Deja que tu código te insulte.** Agrega `--roast-es` al final:

```bash
repo-xray "C:\Users\tu-usuario\Desktop\mi-proyecto" --roast-es
```

**Mira cómo cambió tu calificación con el tiempo.** Necesita [Git](https://git-scm.com/downloads) y un proyecto con commits:

```bash
repo-xray "C:\Users\tu-usuario\Desktop\mi-proyecto" --history
```

## Entender el resultado

| Calificación | En pantalla | Significa |
| --- | --- | --- |
| 80 a 100 | Healthy | Sano |
| 50 a 79 | Needs some love | Necesita cariño |
| 0 a 49 | Urgent | Urgente |

| En pantalla | Qué es | Cómo se arregla |
| --- | --- | --- |
| Possible secrets | Contraseñas o claves escritas en el código | Cámbialas por unas nuevas donde las creaste. Guarda las nuevas en un archivo `.env` que esté en `.gitignore`. |
| Giant files | Archivos demasiado largos | Divídelos en archivos más pequeños, cada uno con una sola tarea. |
| Missing project files | Falta `README` o `.gitignore` | Crea el archivo. El README explica tu proyecto; `.gitignore` dice qué no debe subir Git. |
| TODO / FIXME | Notas de cosas pendientes | Termínalas, o borra las que ya no importan. |
| Debug prints | Mensajes que usaste para probar | Bórralos. Deja los que tus usuarios necesitan. |
| Commented-out code | Código desactivado | Bórralo. Si usas Git, las versiones anteriores quedan en su historial. |
| Duplicate files | Archivos repetidos | Deja una sola copia. |
| Empty files | Archivos vacíos | Bórralos o escribe lo que faltaba. |

Empieza por **Possible secrets**, si aparece alguno: cualquiera que vea el código puede usar esas claves.

`payments.js:12` significa la línea 12 del archivo `payments.js`.

## ¿Algo salió mal?

| Lo que ves | Qué hacer |
| --- | --- |
| `python` no se reconoce, o se abre Microsoft Store | Instala Python otra vez (paso 1), cierra la terminal y abre una nueva. |
| `repo-xray` no se reconoce, o command not found | Usa `python -m repo_xray_cli` en lugar de `repo-xray`. En Mac o Linux, `python3 -m repo_xray_cli`. |
| `externally-managed-environment` | Instala [pipx](https://pipx.pypa.io) y ejecuta `pipx install https://github.com/misaglight04-ux/repo-xray/archive/refs/heads/main.zip` |
| this is not a project folder | Escribe `repo-xray` y un espacio, arrastra la carpeta de tu proyecto a la ventana y presiona Enter. |
| Could not read the git history | `--history` necesita Git instalado y un proyecto con commits. Lo demás funciona sin Git. |

¿Sigues con problemas? [Abre un issue](https://github.com/misaglight04-ux/repo-xray/issues) y pega el mensaje que ves.

Para desinstalarlo: `python -m pip uninstall repo-xray`
