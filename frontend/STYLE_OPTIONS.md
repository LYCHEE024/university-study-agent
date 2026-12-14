# Magic Learning Content Style Options

## Current Style: Notion-Inspired (Applied)

Clean, professional, and minimal design inspired by Notion.

**Characteristics:**
- Text size: 16px (base) for body, 48px for H2
- Colors: Gray scale (gray-700 for text, gray-900 for headings)
- Spacing: Comfortable (leading-7, mb-4)
- Code: Light gray background with red text for inline code
- Tables: Clean borders with gray-50 header background
- Links: Blue with subtle underline

---

## Alternative Style 1: Medium-Inspired

Elegant reading experience with larger text and generous spacing.

**To apply, replace the components section with:**

```tsx
components={{
  h2: ({ node, children, ...props }) => (
    <h2 className="text-4xl font-bold text-gray-900 mt-16 mb-6 first:mt-0 leading-tight" {...props}>
      {children}
    </h2>
  ),
  h3: ({ node, children, ...props }) => (
    <h3 className="text-3xl font-semibold text-gray-900 mt-12 mb-4" {...props}>
      {children}
    </h3>
  ),
  h4: ({ node, children, ...props }) => (
    <h4 className="text-2xl font-semibold text-gray-800 mt-8 mb-3" {...props}>
      {children}
    </h4>
  ),
  p: ({ node, children, ...props }) => (
    <p className="text-xl leading-8 text-gray-800 mb-6" {...props}>
      {children}
    </p>
  ),
  strong: ({ node, children, ...props }) => (
    <strong className="font-bold text-gray-900" {...props}>
      {children}
    </strong>
  ),
  code: ({ node, inline, className, children, ...props }) => {
    if (inline) {
      return (
        <code className="px-2 py-1 bg-gray-100 text-gray-800 rounded font-mono text-base" {...props}>
          {children}
        </code>
      );
    }
    return (
      <code className="block bg-gray-900 text-gray-100 p-6 rounded-lg overflow-x-auto text-base font-mono my-8 leading-7" {...props}>
        {children}
      </code>
    );
  },
  ul: ({ node, children, ...props }) => (
    <ul className="space-y-3 my-6 ml-8 list-disc marker:text-gray-500" {...props}>
      {children}
    </ul>
  ),
  li: ({ node, children, ...props }) => (
    <li className="text-xl leading-8 text-gray-800 pl-2" {...props}>
      {children}
    </li>
  ),
  blockquote: ({ node, children, ...props }) => (
    <blockquote className="border-l-4 border-gray-400 pl-6 pr-4 py-4 my-8 text-xl italic text-gray-700" {...props}>
      {children}
    </blockquote>
  ),
  // ... (similar pattern for other elements)
}
```

**Characteristics:**
- Larger text: 20px (xl) for body
- More spacing: leading-8, mb-6
- Dark code blocks for contrast
- Elegant italic blockquotes

---

## Alternative Style 2: GitHub-Inspired

Developer-friendly with monospace accents and clean tables.

**To apply, replace the components section with:**

```tsx
components={{
  h2: ({ node, children, ...props }) => (
    <h2 className="text-3xl font-semibold text-gray-900 mt-10 mb-4 pb-2 border-b-2 border-gray-200 first:mt-0" {...props}>
      {children}
    </h2>
  ),
  h3: ({ node, children, ...props }) => (
    <h3 className="text-2xl font-semibold text-gray-900 mt-8 mb-3" {...props}>
      {children}
    </h3>
  ),
  p: ({ node, children, ...props }) => (
    <p className="text-base leading-6 text-gray-700 mb-4" {...props}>
      {children}
    </p>
  ),
  code: ({ node, inline, className, children, ...props }) => {
    if (inline) {
      return (
        <code className="px-1.5 py-0.5 bg-gray-100 text-gray-900 rounded text-sm font-mono border border-gray-200" {...props}>
          {children}
        </code>
      );
    }
    return (
      <code className="block bg-gray-50 text-gray-900 p-4 rounded-md overflow-x-auto text-sm font-mono my-4 leading-6 border border-gray-300" {...props}>
        {children}
      </code>
    );
  },
  table: ({ node, children, ...props }) => (
    <div className="overflow-x-auto my-6">
      <table className="min-w-full border-collapse border border-gray-300" {...props}>
        {children}
      </table>
    </div>
  ),
  th: ({ node, children, ...props }) => (
    <th className="px-4 py-2 text-left text-sm font-semibold text-gray-900 bg-gray-100 border border-gray-300" {...props}>
      {children}
    </th>
  ),
  td: ({ node, children, ...props }) => (
    <td className="px-4 py-2 text-sm text-gray-700 border border-gray-300" {...props}>
      {children}
    </td>
  ),
  // ... (similar pattern for other elements)
}
```

**Characteristics:**
- Compact text: 16px (base)
- Border under H2 headings
- Light code blocks with borders
- GitHub-style tables with borders

---

## Alternative Style 3: Bear/Apple Notes-Inspired

Warm, friendly design with subtle colors and rounded elements.

**To apply, replace the components section with:**

```tsx
components={{
  h2: ({ node, children, ...props }) => (
    <h2 className="text-3xl font-bold text-gray-900 mt-12 mb-4 first:mt-0" {...props}>
      {children}
    </h2>
  ),
  h3: ({ node, children, ...props }) => (
    <h3 className="text-2xl font-semibold text-gray-800 mt-8 mb-3" {...props}>
      {children}
    </h3>
  ),
  p: ({ node, children, ...props }) => (
    <p className="text-lg leading-7 text-gray-700 mb-4" {...props}>
      {children}
    </p>
  ),
  code: ({ node, inline, className, children, ...props }) => {
    if (inline) {
      return (
        <code className="px-2 py-0.5 bg-orange-50 text-orange-700 rounded-md font-mono text-sm" {...props}>
          {children}
        </code>
      );
    }
    return (
      <code className="block bg-gray-800 text-gray-100 p-5 rounded-xl overflow-x-auto text-sm font-mono my-5 leading-6" {...props}>
        {children}
      </code>
    );
  },
  ul: ({ node, children, ...props }) => (
    <ul className="space-y-2 my-4 ml-6 list-disc marker:text-orange-500" {...props}>
      {children}
    </ul>
  ),
  blockquote: ({ node, children, ...props }) => (
    <blockquote className="border-l-4 border-orange-400 bg-orange-50 pl-4 pr-4 py-3 my-5 text-base text-gray-700 rounded-r-lg" {...props}>
      {children}
    </blockquote>
  ),
  a: ({ node, children, ...props }) => (
    <a className="text-orange-600 hover:text-orange-700 underline decoration-orange-300 hover:decoration-orange-500 transition-colors" {...props}>
      {children}
    </a>
  ),
  // ... (similar pattern for other elements)
}
```

**Characteristics:**
- Warm colors: Orange accents
- Rounded elements: rounded-xl, rounded-lg
- Friendly feel with orange markers
- Medium text size: 18px (lg)

---

## Alternative Style 4: Minimalist/Zen

Ultra-clean with maximum whitespace and subtle typography.

**To apply, replace the components section with:**

```tsx
components={{
  h2: ({ node, children, ...props }) => (
    <h2 className="text-2xl font-medium text-gray-900 mt-16 mb-6 first:mt-0" {...props}>
      {children}
    </h2>
  ),
  h3: ({ node, children, ...props }) => (
    <h3 className="text-xl font-medium text-gray-800 mt-12 mb-4" {...props}>
      {children}
    </h3>
  ),
  p: ({ node, children, ...props }) => (
    <p className="text-base leading-8 text-gray-600 mb-8" {...props}>
      {children}
    </p>
  ),
  strong: ({ node, children, ...props }) => (
    <strong className="font-medium text-gray-900" {...props}>
      {children}
    </strong>
  ),
  code: ({ node, inline, className, children, ...props }) => {
    if (inline) {
      return (
        <code className="px-1.5 py-0.5 bg-gray-50 text-gray-700 rounded font-mono text-sm" {...props}>
          {children}
        </code>
      );
    }
    return (
      <code className="block bg-gray-50 text-gray-700 p-6 rounded overflow-x-auto text-sm font-mono my-8 leading-7" {...props}>
        {children}
      </code>
    );
  },
  ul: ({ node, children, ...props }) => (
    <ul className="space-y-4 my-8 ml-6 list-disc marker:text-gray-300" {...props}>
      {children}
    </ul>
  ),
  li: ({ node, children, ...props }) => (
    <li className="text-base leading-8 text-gray-600 pl-2" {...props}>
      {children}
    </li>
  ),
  blockquote: ({ node, children, ...props }) => (
    <blockquote className="border-l-2 border-gray-200 pl-6 pr-4 py-2 my-8 text-base text-gray-500 italic" {...props}>
      {children}
    </blockquote>
  ),
  // ... (similar pattern for other elements)
}
```

**Characteristics:**
- Maximum whitespace: mb-8, mt-16
- Subtle colors: gray-600 for text
- Thin borders: border-l-2
- Medium font weights (not bold)
- Very clean and zen-like

---

## How to Switch Styles

1. Open `/Users/yuzhe/Desktop/university-study-agent/frontend/components/study/GeneratedContentViewer.tsx`
2. Find the `components={{` section inside `<ReactMarkdown>`
3. Replace the entire `components` object with your chosen style
4. Save the file - the dev server will auto-reload

## Customization Tips

You can mix and match elements from different styles:
- Use Notion's clean tables with Medium's larger text
- Use GitHub's bordered code blocks with Bear's warm colors
- Adjust any `text-*` class to change font size
- Adjust any `leading-*` class to change line height
- Adjust any `mb-*` or `mt-*` class to change spacing
- Change color classes (gray-*, blue-*, orange-*) for different themes

## Current Applied Style

✅ **Notion-Inspired** - Clean, professional, minimal
