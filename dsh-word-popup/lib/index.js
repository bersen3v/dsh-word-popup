/**
 * Hover-translation plugin, node half.
 *
 * Pure display plugin: the empty apply exists only so the package appears in the
 * profile's Loader; the browser half ships via exports["./client"] and is
 * discovered through the package.json `dsh.client` declaration.
 */

/** Host plugin body — no host-side behavior for this display plugin. */
export function apply() {}
