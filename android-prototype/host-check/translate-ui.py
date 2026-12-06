from pathlib import Path
p=Path('android-prototype/app/src/flatout/com/LauncherActivity.java')
s=p.read_text()
translations={
'FlatOut 2 — native prototype':'FlatOut 2 — тестовая сборка',
'Select the original Files folder. The app validates your current EXE and D3DX before copying game archives. Originals and existing saves are read only. A fresh private Savegame is created. Native gameplay remains experimental.':'Выберите папку Files с игрой. Сначала приложение проверит файлы, затем скопирует их. Исходная игра и сохранения останутся без изменений. В приложении будут отдельные новые сохранения. Работа игры пока проверяется.',
'Select game folder / resume import':'Выбрать папку игры / продолжить копирование',
'Validate and play':'Играть',
'Cancel import (keep progress)':'Отменить копирование',
'Cancelling after the current read…':'Останавливаем копирование…',
'View logs':'Посмотреть журнал',
'Export logs':'Сохранить журналы в файл',
'Private game copy found. Validate before starting.':'Игра скопирована. Нажмите «Играть».',
'No private game copy. Select Files to begin.':'Сначала выберите папку Files с игрой.',
'Logs exported.':'Журналы сохранены.',
'Log export failed: ':'Не удалось сохранить журналы: ',
'Checking private executable and engine…':'Проверяем игру перед запуском…',
'Native engine libmain.so is unavailable. This package cannot start the game.':'В сборке отсутствует игровой движок libmain.so. Запуск невозможен.',
'Cannot start: ':'Не удалось запустить игру: ',
'No logs yet.':'Журнал пока пуст.',
'Private logs (last 32 KiB per file)':'Журналы — последние записи',
'Close':'Закрыть',
'Preparing import…':'Подготовка копирования…',
'Import cancelled; completed files retained. Select the same folder to resume.':'Копирование отменено. Готовые файлы сохранены. Выберите ту же папку, чтобы продолжить.',
'Cannot read ':'Не удалось прочитать ',
'Private copy ready. Validate and play; native execution is experimental.':'Игра скопирована. Нажмите «Играть». Это тестовая сборка.',
'A private game copy already exists; it was preserved.':'Игра уже скопирована. Существующая копия сохранена.',
'Cannot list selected folder':'Не удалось открыть список файлов выбранной папки.',
'Unknown or empty file size: ':'Файл пуст или его размер неизвестен: ',
'Ambiguous filename: ':'Найдено несколько файлов с одинаковым именем: ',
'Missing required root file: ':'В выбранной папке отсутствует обязательный файл: ',
'Validating current EXE and official D3DX before archive copy…':'Проверяем FlatOut2.exe и d3dx9_30.dll перед копированием…',
'Unsupported FlatOut2.exe. This build requires your exact current 2,990,080-byte variant.':'Неподдерживаемый FlatOut2.exe. Нужен ваш текущий файл: 2 990 080 байт, MD5 40078c35de1366488d7c3dc761008cd4.',
'Unsupported d3dx9_30.dll; exact official x86 DLL required.':'Неподдерживаемый d3dx9_30.dll. Нужен официальный x86-файл: 2 388 176 байт, SHA-256 5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532.',
'Cannot save resume state':'Не удалось сохранить состояние копирования.',
'Cannot create private staging folder':'Не удалось создать папку для копирования.',
'Import size overflow':'Суммарный размер выбранных файлов слишком велик.',
'Not enough private space. Need ':'Недостаточно места для приложения. Нужно свободно ',
' MiB free; completed import files can resume.':' МиБ. Готовые файлы сохранены, копирование можно продолжить.',
'Copying ':'Копирование ',
' MiB':' МиБ',
'Source changed during copy: ':'Исходный файл изменился во время копирования: ',
'Private storage filled; import can resume.':'Закончилось место для приложения. Освободите место и продолжите копирование.',
'Incomplete source read: ':'Не удалось прочитать файл полностью: ',
'Cannot commit private file: ':'Не удалось сохранить скопированный файл: ',
'Cannot save file resume state':'Не удалось сохранить состояние скопированного файла.',
'Cannot create fresh Savegame directory':'Не удалось создать папку для новых сохранений.',
'Cannot commit game folder; staging retained.':'Не удалось завершить подготовку игры. Скопированные файлы сохранены.',
}
for old,new in translations.items():
 if old not in s: print('missing',old)
 s=s.replace(old,new)
s=s.replace('PICK = 10, EXPORT = 11','PICK = 10, EXPORT = 11, GAME = 12')
s=s.replace('super.onActivityResult(request,result,data); if(result!=RESULT_OK', 'super.onActivityResult(request,result,data); if(request==GAME) { if(data!=null && data.hasExtra("startup_error")) show("Не удалось запустить игру: "+data.getStringExtra("startup_error"),0); return; } if(result!=RESULT_OK')
s=s.replace('else startActivity(new Intent(this,GameActivity.class));','else startActivityForResult(new Intent(this,GameActivity.class),GAME);')
p.write_text(s)
p=Path('android-prototype/app/src/flatout/com/GameData.java');s=p.read_text().replace('Unsupported or damaged ','Файл не поддерживается или повреждён: ').replace('Missing private file: ','В копии игры отсутствует файл: ').replace('Private Savegame directory is missing','Отсутствует папка для сохранений игры.');p.write_text(s)
p=Path('android-prototype/app/src/flatout/com/GameActivity.java');s=p.read_text();s=s.replace('private Controls controls;','private Controls controls;\n    private boolean preflightPassed;\n    @Override public void loadLibraries() {\n        // SDLActivity catches this before JNI setup, surface creation or SDLMain.\n        if (!preflightPassed) throw new IllegalStateException("Проверка файлов игры не пройдена.");\n        super.loadLibraries();\n    }')
s=s.replace('super.onCreate(saved);\n        if(failure!=null) {GameData.log(this,"Game preflight rejected: "+failure);finish();return;}','preflightPassed = failure == null;\n        super.onCreate(saved);\n        if(failure!=null) {GameData.log(this,"Game preflight rejected: "+failure);setResult(RESULT_CANCELED,new android.content.Intent().putExtra("startup_error",failure));finish();return;}')
s=s.replace('"Nitro","Brake"','"Нитро","Тормоз"').replace('Touch driving controls: arrows, Enter, Escape, left Control nitro, Space brake, R reset','Сенсорное управление: стрелки, Enter, Esc, левый Control — нитро, пробел — тормоз, R — возврат на трассу')
p.write_text(s)
p=Path('android-prototype/app/AndroidManifest.xml');s=p.read_text().replace('FlatOut 2 prototype','FlatOut 2 — тестовая сборка');p.write_text(s)
