#!/usr/bin/env python3
"""
Script principal para generar código intermedio (IR) a partir de programas B-Minor.

Uso:
    python main.py archivo.bminor
    python main.py archivo.bminor -o salida.ir
    python main.py archivo.bminor --run  # Ejecutar el IR con irinterp.py
"""

import sys
import os
from lexer import Lexer
from parser import Parser
from ircode import IRCodeGen


def compile_and_run(input_path: str, output_path: str = None, run_ir: bool = False):
    """
    Compila un archivo .bminor y opcionalmente ejecuta el IR.
    
    Args:
        input_path: Ruta al archivo .bminor
        output_path: Ruta de salida (opcional)
        run_ir: Si True, ejecuta el IR con el intérprete
    """
    # Leer archivo fuente
    with open(input_path, 'r', encoding='utf-8') as f:
        source_code = f.read()
    
    # Tokenización
    lexer = Lexer()
    tokens = lexer.tokenize(source_code)
    
    # Parsing
    parser = Parser(tokens)
    ast = parser.parse()
    
    # Generación de IR
    ir_program = IRCodeGen.generate(ast)
    ir_code = ir_program.format()
    
    # Escribir salida
    if output_path is None:
        output_path = input_path.replace('.bminor', '.ir')
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(ir_code)
    
    print(f"✓ Compilación exitosa: {input_path} → {output_path}")
    print("\n--- Código IR generado ---")
    print(ir_code)
    print("--- Fin del código IR ---\n")
    
    # Ejecutar si se solicita
    if run_ir:
        try:
            from irinterp import IRInterpreter
            
            print("Ejecutando IR...")
            interp = IRInterpreter(ir_program)
            interp.run()
            
            if interp.output:
                print("\n--- Salida del programa ---")
                print("".join(interp.output))
                print("--- Fin de la salida ---")
            
        except ImportError:
            print("Nota: irinterp.py no disponible para ejecutar el IR")
        except Exception as e:
            print(f"Error durante la ejecución: {e}")
            import traceback
            traceback.print_exc()


def main():
    if len(sys.argv) < 2:
        print("Uso: python main.py archivo.bminor [-o salida.ir] [--run]")
        print("\nEjemplos:")
        print("  python main.py test/suma.bminor")
        print("  python main.py test/suma.bminor -o output.ir")
        print("  python main.py test/suma.bminor --run")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = None
    run_ir = False
    
    # Parsear argumentos adicionales
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == '-o' and i + 1 < len(sys.argv):
            output_file = sys.argv[i + 1]
            i += 2
        elif sys.argv[i] == '--run':
            run_ir = True
            i += 1
        else:
            i += 1
    
    # Verificar que el archivo existe
    if not os.path.exists(input_file):
        print(f"Error: archivo no encontrado: {input_file}")
        sys.exit(1)
    
    try:
        compile_and_run(input_file, output_file, run_ir)
        
    except Exception as e:
        print(f"Error durante la compilación: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
