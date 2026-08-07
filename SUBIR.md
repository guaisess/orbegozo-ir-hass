# Subir a GitHub

Desde la carpeta del repositorio:

```bash
git init -b main
git add .
git commit -m "Integración Orbegozo IR: lámpara con ventilador"
```

## Con gh (crea el repo y sube de una vez)

```bash
gh repo create orbegozo-ir-hass --public --source=. --push
```

## Sin gh (repo vacío creado a mano en github.com)

```bash
git remote add origin git@github.com:guaisess/orbegozo-ir-hass.git
git push -u origin main
```

## Para que HACS lo acepte

Al publicar una versión, HACS descarga por etiqueta:

```bash
git tag v1.0.0
git push origin v1.0.0
gh release create v1.0.0 --title "1.0.0" --notes "Primera versión"
```

La versión de la etiqueta debe coincidir con `version` en `manifest.json`.
