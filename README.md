Representacion intermedia IR

Estudiantes
Jonathan David Ochoa Echeverri
Juan Camilo Gil Ramírez
Juan José Ruiz Mellizo

## 📝 Especificación del Código Intermedio (IR)

El IR generado es un lenguaje de bajo nivel basado en instrucciones de tres direcciones y registros virtuales (`R_n`). Las instrucciones principales son:

| Instrucción | Descripción |
| :--- | :--- |
| `ALLOCI <var>` / `ALLOCF` | Reserva espacio en memoria local para variables enteras o flotantes. |
| `MOVI <val>, <reg>` / `MOVF` | Mueve un literal entero/flotante a un registro. |
| `MOVB <val>, <reg>` | Mueve un valor de byte o carácter a un registro. |
| `LOADI <var>, <reg>` | Carga el valor de una variable de memoria a un registro. |
| `STOREI <reg>, <var>` | Almacena el valor de un registro en una variable de memoria. |
| `ADDI`, `SUBI`, `MULTI`, `DIVI`, `MODI` | Operaciones aritméticas enteras entre registros (`Reg1 op Reg2 -> Reg3`). |
| `CMPI <op>, <r1>, <r2>, <r3>`| Compara dos registros usando un operador (`<=`, `==`, `>`, etc.) y guarda el resultado (0 o 1) en `r3`. |
| `LABEL <name>` | Define un punto de destino para saltos en el flujo de control. |
| `BRANCH <label>` | Salto incondicional hacia una etiqueta. |
| `CBRANCH <reg>, <l1>, <l2>` | Salto condicional: va a `l1` si el registro es verdadero (1) o a `l2` si es falso (0). |
| `PRINTI <reg>` / `PRINTS` | Imprime el contenido de un registro o una dirección de memoria en la salida estándar. |
| `RET <reg>` | Retorna de una función devolviendo el valor contenido en el registro. |
| `DATAS <name>, <bytes>` | Declaración global de datos estáticos (utilizado para almacenar cadenas de caracteres). |
| `ADDR <name>, <reg>` | Obtiene la dirección de memoria de un bloque de datos global y la deposita en un registro. |

---

## 💻 Requisitos y Configuración

El proyecto está diseñado para funcionar de manera nativa y autónoma utilizando **Python 3.7 o superior**. No requiere bibliotecas de terceros ni dependencias externas.

### Clonar o descargar el proyecto
Asegúrate de tener todos los archivos `.py` en el mismo directorio de trabajo para garantizar las importaciones correctas entre módulos.

---

## 🚀 Instrucciones de Uso

El script `main.py` actúa como la interfaz de línea de comandos (CLI) del sistema. Soporta la generación del archivo IR y su ejecución inmediata.

### 1. Compilar y generar el archivo IR
Para traducir un archivo de código fuente B-Minor a su equivalente en representación intermedia:


Por defecto, esto creará un archivo llamado test/primes.ir en la misma ruta.

2. Especificar un archivo de salida personalizado
Si deseas definir el nombre o ruta del archivo de salida de la traducción:

Bash
python main.py test/suma.bminor -o salida_personalizada.ir
3. Compilar y Ejecutar inmediatamente
Para compilar el código fuente y pasarlo directamente por el intérprete virtual de IR sin necesidad de un paso secundario:

Bash
python main.py test/primes.bminor --run
📊 Demostración de Funcionamiento
Código Fuente en B-Minor (suma.bminor)
// prueba basica
main: function void () = {
    i: integer = 1;
    s: integer = 0;
    
    while (i <= 100) {
        s += i;
        i += 1;
    }
    print s;
}
Código Intermedio Generado (suma.ir)
Al procesar el archivo anterior, el compilador genera un flujo de instrucciones lineales optimizado para la máquina virtual:

Fragmento de código
function main() -> void
  ALLOCI i
  MOVI 1, R1
  STOREI R1, i
  ALLOCI s
  MOVI 0, R2
  STOREI R2, s
  LABEL "'Lwhile_test1'"
  LOADI i, R3
  MOVI 100, R4
  CMPI <=, R3, R4, R5
  CBRANCH R5, "'Lwhile_body2'", "'Lwhile_end3'"
  LABEL "'Lwhile_body2'"
  LOADI s, R6
  LOADI i, R7
  ADDI R6, R7, R8
  STOREI R8, s
  LOADI i, R9
  MOVI 1, R10
  ADDI R9, R10, R11
  STOREI R11, i
  BRANCH "'Lwhile_test1'"
  LABEL "'Lwhile_end3'"
  LOADI s, R12
  PRINTI R12
  RET
Salida de la Ejecución (--run)
Plaintext
--- Ejecutando el código IR con irinterp ---
5050
--- Fin de la salida ---
⚙️ Detalles de Implementación Avanzada
Gestión de Cadenas (Strings): Dado que las arquitecturas de bajo nivel no manejan cadenas nativas directamente, ircode.py extrae los literales de cadena del AST, los convierte en secuencias de enteros (códigos ASCII terminados en cero) en la sección # Globals con la instrucción DATAS, y utiliza la instrucción ADDR para cargar sus punteros durante la ejecución del programa.

Flujo de Control Estricto: Las estructuras de alto nivel if-else, while y for se aplanan por completo mediante etiquetas secuenciales autogeneradas (Lthen, Lend, Lwhile_test, etc.) y saltos condicionales basados en el valor de verdad booleano evaluado en un registro.

```bash
python main.py test/primes.bminor
