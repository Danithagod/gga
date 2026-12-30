// Web Awesome components used by the Studio, plus safe Markdown for agent replies.
// Everything is bundled: the Studio never loads anything from the network.
import '@awesome.me/webawesome/dist/components/dialog/dialog.js';
import '@awesome.me/webawesome/dist/components/dropdown/dropdown.js';
import '@awesome.me/webawesome/dist/components/dropdown-item/dropdown-item.js';
import '@awesome.me/webawesome/dist/components/lightbox/lightbox.js';
import '@awesome.me/webawesome/dist/components/lightbox-item/lightbox-item.js';
import '@awesome.me/webawesome/dist/components/option/option.js';
import '@awesome.me/webawesome/dist/components/select/select.js';
import '@awesome.me/webawesome/dist/components/switch/switch.js';
import '@awesome.me/webawesome/dist/components/toast/toast.js';
import '@awesome.me/webawesome/dist/components/toast-item/toast-item.js';
import '@awesome.me/webawesome/dist/components/tooltip/tooltip.js';
import { registerIconLibrary } from '@awesome.me/webawesome/dist/components/icon/library.js';
import DOMPurify from 'dompurify';
import { marked } from 'marked';

// The default icon library is a CDN. Point it at an empty local icon so a stray name cannot reach it.
registerIconLibrary('default', {
  resolver: () => 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"/%3E',
});

marked.use({ gfm: true, breaks: true });

window.StudioUI = {
  /** Markdown from an agent to HTML with no scripts, styles, forms, media or remote content. */
  markdown(text) {
    return DOMPurify.sanitize(marked.parse(String(text ?? '')), {
      ALLOWED_TAGS: ['p', 'br', 'strong', 'em', 'del', 'code', 'pre', 'ul', 'ol', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'hr', 'table', 'thead', 'tbody', 'tr', 'th', 'td'],
      ALLOWED_ATTR: ['start'],
    });
  },
};
