# Packaging Guide (PyInstaller)

Поддерживаемые таргеты:
- Windows: `exe`
- Linux: `deb`, `AppImage`
- macOS: `.app`

## Важно про кросс-сборку

- `exe` собирается на Windows runner.
- `.app` собирается на macOS runner.
- `deb`/`AppImage` собираются на Linux runner.

Кросс-компиляция между ОС ограничена и не рекомендуется.

## Подготовка

```bash
python -m pip install pyinstaller
```

Для `deb`:
- установить `fpm` (или использовать `dpkg-deb` workflow).

Для `AppImage`:
- установить `appimagetool`.

## Команды

### Windows exe
```bash
./scripts/build_exe.sh
```

### Linux deb
```bash
./scripts/build_deb.sh
```

### Linux AppImage
```bash
./scripts/build_appimage.sh
```

### macOS app
```bash
./scripts/build_macos.sh
```

### Авто по текущей ОС
```bash
./scripts/build_all.sh
```

## Артефакты

- бинарники и пакеты складываются в `dist/` и `build/`.
- эти директории игнорируются в `.gitignore`.
