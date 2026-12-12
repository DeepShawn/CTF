export function toolHref(id, subsection = '') {
  if (id === 'python') return '#/python';
  return '#/tool/' + encodeURIComponent(id.replaceAll('_', '-')) + (subsection ? '/' + subsection : '');
}
