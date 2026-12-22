# win-tidy

Windows'ta **neyin yer kapladığını** ve **açılışta neyin çalıştığını** gösteren küçük bir araç.
`disk` ve `startup` salt okunurdur; `clean` yalnızca onayınızla siler. Ek paket gerektirmez (Python 3.11+).

## Kullanım

```powershell
python -m wintidy disk C:\Projeler
```

```powershell
python -m wintidy startup
```

`disk` geçici dosyaları, pip ve npm önbelleklerini ve verdiğiniz klasörlerdeki yeniden üretilebilen
klasörleri (`node_modules`, sanal ortamlar, Maven/Cargo çıktıları) büyükten küçüğe listeler.
Bir klasör yalnızca işaret dosyası varsa (`package.json`, `pyvenv.cfg`, `pom.xml` ...) sayılır.
OneDrive'da yalnızca bulutta duran dosyalar diskte yer kaplamadığı halde boyuta dahil görünür.

`startup` Run kayıt anahtarlarını ve Başlangıç klasörlerini listeler.

## Temizlik

```powershell
python -m wintidy clean --dry-run
```

```powershell
python -m wintidy clean
```

- Yalnızca pip önbelleği, npm önbelleği ve 7 günden eski geçici dosyalar silinebilir. Proje klasörlerine dokunulmaz.
- Her kategori için ayrı onay istenir; yalnızca `evet` kabul edilir. Onayı atlayan bir seçenek yoktur.
  Etkileşimli terminal yoksa (betik, zamanlanmış görev) hiçbir şey silinmez.
- Silme **kalıcıdır**. Silinen dosyaların listesi `%LOCALAPPDATA%\win-tidy\` altına yazılır.
- Kullanımdaki dosyalar atlanır; sembolik bağ ve junction içine girilmez.

## Test

```powershell
python -m pip install pytest
```

```powershell
python -m pytest
```
