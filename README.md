Quantum — это менеджер паролей, находящийся в одном файле Python и не требует интернета. Все ваши пароли хранятся в одном зашифрованном файле на вашем компьютере, а ключом служит только мастер-пароль, который вы придумываете сами.

Единственное требование — Python версии 3.10 или новее. Скачайте его с сайта https://www.python.org/. При установке на Windows обязательно поставьте галочку «Add Python to PATH», иначе система не увидит программу.

Установка. Создайте отдельную папку, например Quantum на рабочем столе. Положите туда два файла: main.py и quantum.bat. Всё. Никаких установщиков, никаких библиотек.

Первый запуск. Откройте quantum.bat. Программа предложит выбрать язык интерфейса — русский, английский или китайский — и задать мастер-пароль не короче восьми символов. Это самый важный шаг, и вот почему: мастер-пароль нигде не хранится. Он не записывается в файл, не отправляется на сервер, его невозможно восстановить. Забудете — потеряете все данные. Поэтому используйте длинную фразу, которую точно запомните, и держите её отдельно от файла хранилища.

![Screenshot](assets/appworking.png)

После первого запуска в папке появятся три файла: vault.dat — само хранилище, vault.cfg — выбранный язык, vault.bak — резервная копия, которая создаётся при каждом сохранении. Резервировать имеет смысл только vault.dat: скопируйте его на флешку или в защищённое облако.

После пяти минут бездействия программа блокируется и снова просит мастер-пароль. Выйти можно в любой момент: данные сохраняются на диск сразу после каждого изменения, так что ничего не потеряется.

- English:
Quantum is a single-file password manager. Install Python 3.10+ from https://www.python.org/ and tick "Add to PATH" on Windows. Put main.py and quantum.bat in one folder, then double-click quantum.bat. On first launch pick a language and set a master password of at least eight characters; it is never stored, so if you forget it the vault is lost forever. Use the number menu to add, view, edit, copy and delete entries. Back up vault.dat regularly.
- 中國人:
Quantum 是单文件密码管理器。从 https://www.python.org/ 安装 Python 3.10+，Windows 安装时勾选「Add to PATH」。将 main.py 和 quantum.bat 放入同一文件夹，双击 quantum.bat 启动。首次运行选择语言并设置至少 8 位的主密码；主密码不会被保存，忘记后无法恢复。通过数字菜单可添加、查看、编辑、复制和删除记录。请定期备份 vault.dat。
