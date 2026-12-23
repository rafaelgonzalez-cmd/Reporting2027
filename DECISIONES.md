# Decisiones y diferencias contra el prompt y el HTML de referencia

## Verificado
- Paridad con `reporte_gastos_feb2027.html`: el texto visible de la app (Empresa ejemplo, febrero 2027) es idéntico al de la referencia (`tests/test_parity.py`), salvo las diferencias de abajo.
- 11 pruebas automáticas: paridad, mes base (enero), visualizador solo ve meses cerrados, roles, escritura solo de administrador, escape de texto manual, casos límite (sin presupuesto, costo, proveedores), gráfica que se acumula y humo de interfaz con `AppTest`.

## NO verificado (requiere tus credenciales)
- Lectura y escritura reales en Google Sheets (`GoogleSheetsSource`): el código está escrito siguiendo la API de gspread, pero no se pudo probar sin tu cuenta de servicio.
- Inicio de sesión con Google (`st.login`): requiere el cliente OAuth. La lógica de roles sí está probada con pruebas unitarias.
- Visualización en un navegador real: el render se validó por texto, no por captura de pantalla.

## Diferencias contra la referencia (intencionales)
1. La etiqueta "DATOS SIMULADOS" solo aparece con `SHOW_SIMULATED_TAG=true`.
2. El subtítulo de la lista de semáforos dice "Semáforos" (la referencia decía "Semáforos (umbrales ilustrativos)").
3. La nota de la sección 8 se escribe con los umbrales leídos de `Parametros` (la referencia tenía +5% escrito a mano; ahora dice +10%).
4. Los colores de variación (`up`/`dn`) siguen la tabla del prompt, no los de la referencia (que se pusieron a mano). No cambia el texto.
5. Los cambios absolutos (días de inventario, rotación, etc.) se calculan sobre los valores redondeados que se ven en pantalla (21.7 a 21.5 = −0.2), como en la referencia.
6. Los encabezados de la tabla de CxP (sección 6) son Dic / Ene / Feb, como en la referencia, en lugar de "Cierre …".
7. Etiquetas de Estado en la sección 8: Verde "Favorable" (gastos fijos y margen), Amarillo "Desfavorable" (gastos fijos), Rojo "Muy desfavorable"; las demás como en el prompt.
8. En el panel de edición no hay arrastrar para reordenar: el orden es el de las filas. Se agregó "Copiar del mes anterior".
9. Los textos manuales de la referencia (mensajes, semáforos y lecturas de febrero) se cargaron como fixture de pruebas. El semáforo de gastos fijos todavía dice "ámbar hasta +5%" porque así lo escribiste en el borrador; edítalo en la app.

## Pendientes / fuera de alcance
- PDF (fase opcional del prompt).
- La altura del reporte en pantalla es una estimación según el número de filas; si algún mes se corta, ajusta la fórmula en `app.py` (`height = ...`).
