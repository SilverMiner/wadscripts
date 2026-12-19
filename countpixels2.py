import omg
from omg.wad import WAD
from omg.txdef import Textures
from collections import Counter

def analyze_texture_palette(wad_path):
    w = WAD(wad_path)
    
    # Явно парсим TEXTURE1/2 и PNAMES из сырых лумпов
    tex_defs = Textures()
    if "TEXTURE1" in w.txdefs:
        tex_defs.from_lumps(w.txdefs["TEXTURE1"], w.txdefs["PNAMES"])
    if "TEXTURE2" in w.txdefs:
        tex_defs.from_lumps(w.txdefs["TEXTURE2"], w.txdefs["PNAMES"])
        
    stats = {}

    for tex_name, tdef in tex_defs.items():
        # Теперь tdef — это TextureDef с атрибутами width/height
        canvas = [None] * (tdef.width * tdef.height)

        for pdef in tdef.patches:
            if pdef.name not in w.patches:
                continue
            
            try:
                patch_lump = w.patches[pdef.name]
                pixels = patch_lump.to_pixels() 
                pw, ph = patch_lump.dimensions
                
                for py in range(ph):
                    ty = pdef.y + py
                    if ty < 0 or ty >= tdef.height:
                        continue
                        
                    row_offset = ty * tdef.width
                    src_row_offset = py * pw
                    
                    for px in range(pw):
                        tx = pdef.x + px
                        if tx < 0 or tx >= tdef.width:
                            continue
                            
                        val = pixels[src_row_offset + px]
                        if val is not None:
                            canvas[row_offset + tx] = val
            except Exception:
                continue

        counter = Counter(p for p in canvas if p is not None)
        stats[tex_name] = counter
        
    return stats

result = analyze_texture_palette("doom.wad")

print(f"Загружено текстур: {len(result)}. Введите имя текстуры для анализа (Ctrl+C для выхода).")

try:
    while True:
        try:
            tex_name = input("\nИмя текстуры: ").strip().upper()
            if not tex_name:
                continue
                
            if tex_name in result:
                stats = result[tex_name]
                total_pixels = sum(stats.values())
                print(f"\n{tex_name} ({total_pixels} непрозрачных пикселей):")
                # Выводим ВСЕ индексы, отсортированные по частоте
                for idx, count in stats.most_common():
                    pct = (count / total_pixels) * 100 if total_pixels > 0 else 0
                    print(f"  Index {idx:>3}: {count:>6} px ({pct:.2f}%)")
            else:
                print(f"Текстура '{tex_name}' не найдена.")
                
        except EOFError:
            # Корректный выход при закрытии stdin
            break
            
except KeyboardInterrupt:
    print("\nВыход.")
