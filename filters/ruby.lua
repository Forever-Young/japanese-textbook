-- Furigana: [東口]{.ruby rt="ひがしぐち"}
-- HTML targets (site, EPUB): <ruby>東口<rt>ひがしぐち</rt></ruby>.
-- PDF (WeasyPrint does not lay out ruby): 東口 with the reading in small type after it, via BOOK_RUBY=inline.
function Span(span)
  if not span.classes:includes('ruby') then return nil end
  local rt = span.attributes['rt']
  if not rt then return nil end
  local base = pandoc.utils.stringify(span.content)
  if os.getenv('BOOK_RUBY') == 'inline' then
    return {pandoc.Str(base), pandoc.Span({pandoc.Str('（' .. rt .. '）')}, pandoc.Attr('', {'rt-inline'}))}
  end
  return pandoc.RawInline('html', '<ruby>' .. base .. '<rt>' .. rt .. '</rt></ruby>')
end
