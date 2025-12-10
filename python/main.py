#!/usr/bin/env python3
"""
Multi-Secret Sharing - Схема разделения мультисекретов.

Точка входа в приложение.
Реализация схемы на основе полиномов Лагранжа для разделения
нескольких секретов между группой участников.

Использование:
    python main.py         - Запуск GUI приложения
    python main.py --cli   - Запуск в режиме командной строки (для тестов)
"""

import sys
import argparse


def main():
    """Главная функция приложения."""
    parser = argparse.ArgumentParser(
        description="Multi-Secret Sharing - Схема разделения мультисекретов"
    )
    parser.add_argument(
        "--cli", 
        action="store_true", 
        help="Запуск в режиме командной строки"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Запуск тестов"
    )
    
    args = parser.parse_args()
    
    if args.test:
        # Запуск тестов
        import pytest
        sys.exit(pytest.main(["-v", "tests/"]))
    
    if args.cli:
        # CLI режим
        print("Multi-Secret Sharing - CLI Mode")
        print("=" * 50)
        run_cli_demo()
    else:
        # GUI режим
        from src.main_window import MainWindow
        app = MainWindow()
        app.run()


def run_cli_demo():
    """Демонстрация работы в режиме командной строки."""
    import os
    import tempfile
    from src.multi_secret_sharing_core import MultiSecretSharingCore
    
    print("\n📋 Демонстрация схемы разделения мультисекретов")
    print("-" * 50)
    
    # Создаём временные файлы секретов
    temp_dir = tempfile.mkdtemp()
    
    try:
        # Создаём тестовые секреты
        secrets_data = [
            b"MASTER_KEY_2024_SECRET",
            b"DATABASE_PASSWORD_XYZ"
        ]
        
        files = []
        print("\n1️⃣  Создание файлов секретов:")
        for i, data in enumerate(secrets_data):
            path = os.path.join(temp_dir, f"secret_{i+1}.txt")
            with open(path, 'wb') as f:
                f.write(data)
            files.append(path)
            print(f"   📄 {path}: {data.decode()}")
        
        # Инициализация ядра
        print("\n2️⃣  Инициализация схемы:")
        core = MultiSecretSharingCore()
        
        # Меняем директорию для сохранения состояния
        old_cwd = os.getcwd()
        os.chdir(temp_dir)
        
        try:
            # Задаём параметры: 5 участников, порог 3
            n, t = 5, 3
            print(f"   • Количество участников (n): {n}")
            print(f"   • Порог восстановления (t): {t}")
            print(f"   • Количество секретов: {len(files)}")
            
            core.set_parameters(n, t, files)
            
            print(f"\n   ✅ Параметры заданы успешно!")
            print(f"   • Простое поле: GF(q), q имеет {core.q.bit_length()} бит")
            
            # Генерация долей
            print("\n3️⃣  Генерация долей участников:")
            core.generate_shares()
            
            print(f"   ✅ Доли сгенерированы для {n} участников")
            print(f"   📁 Доли сохранены в папке 'shares/'")
            
            # Показываем alpha идентификаторы (сокращённо)
            print("\n   Идентификаторы участников (alpha):")
            for i, alpha in enumerate(core.alpha):
                alpha_str = str(alpha)
                if len(alpha_str) > 30:
                    alpha_str = alpha_str[:15] + "..." + alpha_str[-15:]
                print(f"      α_{i+1} = {alpha_str}")
            
            # Восстановление секрета
            print("\n4️⃣  Восстановление секрета:")
            print("   Восстанавливаем секрет #1 с участниками [1, 2, 3]...")
            
            recovered = core.recover_secret(1, [1, 2, 3])
            original = core.secrets[0]
            
            if recovered == original:
                print(f"   ✅ Секрет успешно восстановлен!")
            else:
                print(f"   ❌ Ошибка восстановления!")
            
            # Проверка с другой группой участников
            print("\n   Проверка с другой группой [2, 4, 5]...")
            recovered2 = core.recover_secret(1, [2, 4, 5])
            
            if recovered2 == original:
                print(f"   ✅ Секрет снова успешно восстановлен!")
            else:
                print(f"   ❌ Ошибка восстановления!")
            
            # Экспорт и восстановление из файла
            print("\n5️⃣  Экспорт долей в файл:")
            recovery_file = os.path.join(temp_dir, "recovery_shares.txt")
            core.export_shares_for_recovery(1, [1, 3, 5], recovery_file)
            print(f"   📄 Доли экспортированы в: {recovery_file}")
            
            print("\n   Восстановление из файла...")
            recovered_from_file = core.recover_secret_from_recovery_file(recovery_file)
            
            if recovered_from_file == original:
                print(f"   ✅ Секрет успешно восстановлен из файла!")
            else:
                print(f"   ❌ Ошибка восстановления из файла!")
            
            # Сохранение восстановленного секрета
            print("\n6️⃣  Сохранение восстановленного секрета:")
            output_file = os.path.join(temp_dir, "recovered_secret.bin")
            core.save_big_integer_to_binary_file(recovered, output_file)
            print(f"   📄 Сохранено в: {output_file}")
            
            # Проверяем содержимое
            with open(output_file, 'rb') as f:
                recovered_data = f.read()
            print(f"   📝 Содержимое: {recovered_data.decode()}")
            
            print("\n" + "=" * 50)
            print("✨ Демонстрация завершена успешно!")
            print("=" * 50)
            
        finally:
            os.chdir(old_cwd)
            
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Очистка временных файлов
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()


