# TuiBookmarks
!!! ВНимание !!!
Весь код был сгенерирован нейронкой
###
TUI-менеджер закладок для терминала. Открывает ссылки в браузере, хранит всё в JSON, управляется только с клавиатуры

генерил для себя

### 
Что нужно:
- Python 3.10+
- Textual 8.2.5 или новее (там появились ANSI-темы, без них не заведётся)
- Терминал, который умеет 256 цветов (foot, alacritty, kitty, wezterm — любой современный)
###

Запуск: python main.py (можно добавить alias в шелл)
###
~/.config/bookmarks-tui/bookmarks.json <- тута лежат закладки

###
Управление
a	добавить закладку
d	удалить выбранную (спросит y/n)
o или Enter	открыть в браузере
/	поиск по имени и URL
Esc	сбросить фильтр, вернуться к таблице
g / G	в начало / в конец списка
t	переключить тёмную/светлую ANSI-тему
q	выход
### 
фоточки:
<img width="1888" height="1012" alt="screenshot_20261203_010206-region" src="https://github.com/user-attachments/assets/ba5aa8e8-1ea9-414f-867c-7f6ab8b128e7" />
<img width="791" height="355" alt="screenshot_20261203_010156-region" src="https://github.com/user-attachments/assets/80cecb0f-7b16-40f4-9048-60fc1c04f4f5" />
