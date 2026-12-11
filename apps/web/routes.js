export function toolHref(id) {
  return '#/tool/' + encodeURIComponent(id.replaceAll('_', '-'));
}
