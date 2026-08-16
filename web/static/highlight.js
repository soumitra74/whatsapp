function highlightQuery(text, needle) {
  const frag = document.createDocumentFragment();
  const source = text || "";
  if (!needle) {
    frag.appendChild(document.createTextNode(source));
    return frag;
  }
  const hay = source.toLowerCase();
  const find = needle.toLowerCase();
  let from = 0;
  let idx = hay.indexOf(find, from);
  if (idx < 0) {
    frag.appendChild(document.createTextNode(source));
    return frag;
  }
  while (idx >= 0) {
    if (idx > from) {
      frag.appendChild(document.createTextNode(source.slice(from, idx)));
    }
    const mark = document.createElement("mark");
    mark.textContent = source.slice(idx, idx + find.length);
    frag.appendChild(mark);
    from = idx + find.length;
    idx = hay.indexOf(find, from);
  }
  if (from < source.length) {
    frag.appendChild(document.createTextNode(source.slice(from)));
  }
  return frag;
}
