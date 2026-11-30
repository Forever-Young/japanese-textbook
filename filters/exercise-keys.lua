-- В конец каждого блока упражнений добавляет ссылку на ключи в приложении А.
-- Номер главы берётся из заголовка второго уровня вида «N. Название».
local chapter = nil

function Pandoc(doc)
  for _, b in ipairs(doc.blocks) do
    if b.t == "Header" and b.level == 2 then
      local n = pandoc.utils.stringify(b.content):match("^(%d+)%.")
      chapter = n and tonumber(n) or nil
    elseif b.t == "Div" and b.classes:includes("exercise") and chapter and chapter > 0 then
      b.content:insert(pandoc.Para({
        pandoc.Emph({ pandoc.Str("Ключи:") }),
        pandoc.Space(),
        pandoc.Link({ pandoc.Str("приложение"), pandoc.Space(), pandoc.Str("А,"),
                      pandoc.Space(), pandoc.Str("глава"), pandoc.Space(),
                      pandoc.Str(tostring(chapter)) }, "#keys-" .. chapter),
        pandoc.Str("."),
      }))
    end
  end
  return doc
end
