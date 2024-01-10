
def color_cells(val):
    try:
        # Intenta convertir el valor a flotante
        val = float(val)
        
        if val > 20:
            color = 'firebrick'
        elif val > 15:
            color = 'indianred'
        elif val > 10:
            color = 'lightcoral'
        else:
            color = 'white'
        return 'background-color: %s' % color
    except ValueError:
        # Si la conversión falla (es decir, el valor no es numérico), asigna un color de fondo blanco
        return 'background-color: white'

def styled_table(df,target_col):
    table_html = "<table border='1'>"
    
    # Header
    table_html += "<thead><tr style='background-color: black; color: white;'>"
    for col in df.columns:
        table_html += f"<th>{col}</th>"
    table_html += "</tr></thead>"
    
    # Body
    table_html += "<tbody>"
    for _, row in df.iterrows():
        table_html += "<tr>"
        for col, value in row.iteritems():
            if col in target_col:
                color = color_cells(value)  # Usamos la función color_cells que definimos anteriormente
                table_html += f"<td style='{color}'>{value}</td>"
            else:
                table_html += f"<td>{value}</td>"               
        table_html += "</tr>"
    table_html += "</tbody>"
    
    table_html += "</table>"
    return table_html
