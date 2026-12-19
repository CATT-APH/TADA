-- Pandoc filter for the PDF build (Markdown -> HTML -> tagged PDF).
--
-- 1. Use the frontmatter title only as the document title (the PDF's Title,
--    which screen readers announce), not as an extra heading on the page.
--    Every lesson already starts with its own "# " heading.
-- 2. Turn relative links (other lessons, the PDFs, the zip) into full
--    GitHub links, so they still work from a downloaded PDF.

local REPO = "https://github.com/CATT-APH/TADA/blob/main/"
local source_dir = ""

local function normalize(path)
  local parts = {}
  for part in path:gmatch("[^/]+") do
    if part == ".." then
      if #parts > 0 then table.remove(parts) end
    elseif part ~= "." then
      table.insert(parts, part)
    end
  end
  return table.concat(parts, "/")
end

function Meta(m)
  if m.source_dir then
    source_dir = pandoc.utils.stringify(m.source_dir)
  end
  if m.title and not m.pagetitle then
    m.pagetitle = m.title
  end
  m.title = nil
  return m
end

function Link(el)
  local t = el.target
  if t:match("^%a[%w+.-]*:") or t:match("^#") or t == "" then
    return nil  -- already absolute (https:, mailto:) or an in-page anchor
  end
  local path, frag = t:match("^([^#]*)(#?.*)$")
  local base = source_dir ~= "" and (source_dir .. "/") or ""
  el.target = REPO .. normalize(base .. path) .. frag
  return el
end

-- Files without a frontmatter title: use their first heading as the title.
function Pandoc(doc)
  if not doc.meta.pagetitle then
    for _, block in ipairs(doc.blocks) do
      if block.t == "Header" then
        doc.meta.pagetitle = pandoc.utils.stringify(block.content)
        break
      end
    end
  end
  return doc
end

return { { Meta = Meta }, { Link = Link }, { Pandoc = Pandoc } }
