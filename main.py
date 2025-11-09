import argparse
from pathlib import Path
import tarfile
import os
import shutil
from compression import zstd
import bz2
import time


def create_archive(source : str, output : str,  benchmark_mode: bool = False):
    source = Path(source)
    output = Path(output)

    if not source.exists():
        print(f"Ошибка: директория {source} не существует")
        return False

    extencsion = output.suffix

    if benchmark_mode:
        start_time = time.time()

    if extencsion == ".zstd":
        compress_with_zstd(source, output)
    elif extencsion == ".bz2":
        compress_with_bz2(source, output)
    else:
        print("Выбрано не верное разрешение файла output")
    
    if benchmark_mode:
        end_time = time.time()
        print(f"\n[BENCHMARK] Время, затраченное на создание {output.name}: {end_time - start_time:.4f} секунд")



def compress_with_zstd(source: Path, output: Path): 
    # создаем временный tar-файл если если output - папка
    if source.is_dir():
        temp_tar = output.name + '.temp.tar'

        with tarfile.open(temp_tar, 'w') as tar:
            tar.add(source, arcname=source.name)
    else:
        temp_tar = source
    

    with open(temp_tar, 'rb') as f_in, zstd.open(output, 'wb') as f_out:
        shutil.copyfileobj(f_in, f_out)

    # удаляем временный tar-файл если если output - папка=
    if source.is_dir():
        if os.path.exists(temp_tar):
            os.remove(temp_tar)

    print(f"Сжатия завершено: {output}")


def compress_with_bz2(source: Path, output: Path):
    if source.is_dir():
        temp_tar = str(output) + '.temp.tar'

        with tarfile.open(temp_tar, 'w') as tar:
            tar.add(source, arcname=source.name)
    else:
        temp_tar = source

    with open(temp_tar, 'rb') as f_in, bz2.open(output, 'wb') as f_out:
        shutil.copyfileobj(f_in, f_out)
            
    # удаляем временный tar-файл если если output - папка=
    if source.is_dir():
        if os.path.exists(temp_tar):
            os.remove(temp_tar)

    print(f"Сжатия завершено: {output}")



def extract_archive(source : str, output : str, benchmark_mode: bool = False):
    source = Path(source)
    output = Path(output)

    if not source.exists():
        print(f"Ошибка: директория {source} не существует")
        return False
    
    if not output.exists():
        print(f"Ошибка: директория {output} не существует")
        return False    

    extencsion = source.suffix

    if benchmark_mode:
        start_time = time.time()

    if extencsion == ".zstd":
        decompress_with_zstd(source, output)
    elif extencsion == ".bz2":
        decompress_with_bz2(source, output)
    else:
        print("Выбрано не верное разрешение файла output")

    if benchmark_mode:
        end_time = time.time()
        print(f"\n[BENCHMARK] Время, затраченное на создание {output.name}: {end_time - start_time:.4f} секунд")

def decompress_with_zstd(source: Path, output: Path):
    """Распаковывает Zstandard файл и извлекает содержимое (если это tar-архив)."""
    temp_uncompressed_name = output / (source.stem + '.temp.untar')

    with zstd.open(source, 'rb') as f_in_zstd:
        with open(temp_uncompressed_name, 'wb') as f_out_plain:
            shutil.copyfileobj(f_in_zstd, f_out_plain)

    try:
        with tarfile.open(temp_uncompressed_name, 'r') as tar:
            tar.extractall(output)
            print(f"Распаковано как tar-архив: {source} -> {output}")
    except tarfile.ReadError:
        final_file_name = output / source.stem
        shutil.move(temp_uncompressed_name, final_file_name)
        print(f"Распаковано как одиночный файл: {source} -> {final_file_name}")
    
    if temp_uncompressed_name.exists():
            temp_uncompressed_name.unlink()



def decompress_with_bz2(source, output):
    """Распаковывает BZ2 файл"""
    temp_uncompressed_name = output / (source.stem + '.temp.untar')

    with bz2.BZ2File(source, 'rb') as f_in_bz2:
        with open(temp_uncompressed_name, 'wb') as f_out_plain:
            shutil.copyfileobj(f_in_bz2, f_out_plain)

    try:
        with tarfile.open(temp_uncompressed_name, 'r') as tar:
            tar.extractall(output)
            print(f"Распаковано как tar-архив: {source} -> {output}")
    except tarfile.ReadError:
        final_file_name = output / source.stem
        shutil.move(temp_uncompressed_name, final_file_name)
        print(f"Распаковано как одиночный файл: {source} -> {final_file_name}")

    
    if temp_uncompressed_name.exists():
            temp_uncompressed_name.unlink()

def main():
    parser = argparse.ArgumentParser(description='Архиватор/распаковщик с поддержкой Zstandard и BZ2.')
    
    # Добавление глобального ключа для бенчмарка
    parser.add_argument('-b', '--benchmark', action='store_true', 
                        help='Включить режим замера времени и вывести результат в конце операции.')

    subparsers = parser.add_subparsers(dest='command', help='Доступные команды')
    
    # Парсер для команды создания архива
    create_parser = subparsers.add_parser('create', help='Создать архив')
    create_parser.add_argument('source', help='Исходный файл или директория для архивации')
    create_parser.add_argument('output', help='Выходной файл архива (с расширением .zstd или .bz2)')
    
    # Парсер для команды распаковки архива
    extract_parser = subparsers.add_parser('extract', help='Распаковать архив')
    extract_parser.add_argument('archive', help='Файл архива для распаковки')
    extract_parser.add_argument('output', help='Директория для распаковки (будет создана, если не существует)')
   
    args = parser.parse_args()
    
    if args.command == 'create':
        create_archive(args.source, args.output, benchmark_mode=args.benchmark)
    elif args.command == 'extract':
        extract_archive(args.archive, args.output, benchmark_mode=args.benchmark)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()