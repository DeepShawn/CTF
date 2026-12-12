export function toolHref(id, subsection = '') {
  return '#/tool/' + encodeURIComponent(id.replaceAll('_', '-')) + (subsection ? '/' + subsection : '');
}
