Quantum is a password manager contained in a single Python file and does not require an internet connection. All your passwords are stored in one encrypted file on your computer, and the only key is the master password you create yourself.

The only requirement is Python version 3.10 or newer. Download it from https://www.python.org/. When installing on Windows, be sure to check “Add Python to PATH,” otherwise the system will not find the program.

Installation. Create a separate folder, for example Quantum on your desktop. Put two files in it: main.py and quantum.bat. That’s it. No installers, no libraries.

First launch. Open quantum.bat. The program will prompt you to choose the interface language — Russian, English, or Chinese — and set a master password at least eight characters long. This is the most important step, and here’s why: the master password is not stored anywhere. It is not written to a file, not sent to a server, and cannot be recovered. If you forget it, you will lose all your data. So use a long phrase you will definitely remember, and keep it separate from the vault file.

![Screenshot](assets/appworking.png)

After the first launch, three files will appear in the folder: vault.dat — the vault itself, vault.cfg — the selected language, vault.bak — a backup copy created on every save. It only makes sense to back up vault.dat: copy it to a USB drive or a secure cloud.

After five minutes of inactivity, the program locks and asks for the master password again. You can exit at any time: data is saved to disk immediately after every change, so nothing will be lost.

- 中國人:
Quantum 是单文件密码管理器。从 https://www.python.org/ 安装 Python 3.10+，Windows 安装时勾选「Add to PATH」。将 main.py 和 quantum.bat 放入同一文件夹，双击 quantum.bat 启动。首次运行选择语言并设置至少 8 位的主密码；主密码不会被保存，忘记后无法恢复。通过数字菜单可添加、查看、编辑、复制和删除记录。请定期备份 vault.dat。
