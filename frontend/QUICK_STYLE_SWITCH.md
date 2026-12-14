# Quick Style Switcher

Copy and paste one of these complete style blocks into `GeneratedContentViewer.tsx` at line 153-357.

---

## ✅ CURRENTLY APPLIED: Style 1 - Medium/Reading (Larger Text)

**Characteristics:**
- Large text: 20px (text-xl) for body
- Spacious: More padding and margins
- Dark code blocks for contrast
- Elegant italic blockquotes
- Best for: Long-form reading, educational content

---

## Style 2 - Compact/GitHub (Smaller, Technical)

**Characteristics:**
- Compact text: 16px (text-base) for body
- Borders under headings
- Light code blocks with borders
- Technical, developer-friendly
- Best for: Dense content, technical docs

**To apply:** Replace lines 153-357 with:

```tsx
        {/* STYLE 2: Compact/GitHub - Smaller text, technical, bordered */}
        <div className="max-w-[900px] mx-auto px-16 py-10">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              h2: ({ node, children, ...props }) => (
                <h2
                  className="text-3xl font-semibold text-gray-900 mt-10 mb-4 pb-2 border-b-2 border-gray-200 first:mt-0"
                  {...props}
                >
                  {children}
                </h2>
              ),
              h3: ({ node, children, ...props }) => (
                <h3
                  className="text-2xl font-semibold text-gray-900 mt-8 mb-3"
                  {...props}
                >
                  {children}
                </h3>
              ),
              h4: ({ node, children, ...props }) => (
                <h4
                  className="text-xl font-semibold text-gray-800 mt-6 mb-2"
                  {...props}
                >
                  {children}
                </h4>
              ),
              h5: ({ node, children, ...props }) => (
                <h5
                  className="text-lg font-semibold text-gray-800 mt-4 mb-2"
                  {...props}
                >
                  {children}
                </h5>
              ),
              h6: ({ node, children, ...props }) => (
                <h6
                  className="text-base font-semibold text-gray-700 mt-3 mb-2"
                  {...props}
                >
                  {children}
                </h6>
              ),
              p: ({ node, children, ...props }) => (
                <p
                  className="text-base leading-6 text-gray-700 mb-4"
                  {...props}
                >
                  {children}
                </p>
              ),
              strong: ({ node, children, ...props }) => (
                <strong
                  className="font-semibold text-gray-900"
                  {...props}
                >
                  {children}
                </strong>
              ),
              em: ({ node, children, ...props }) => (
                <em
                  className="italic text-gray-700"
                  {...props}
                >
                  {children}
                </em>
              ),
              code: ({ node, inline, className, children, ...props }) => {
                if (inline) {
                  return (
                    <code
                      className="px-1.5 py-0.5 bg-gray-100 text-gray-900 rounded text-sm font-mono border border-gray-200"
                      {...props}
                    >
                      {children}
                    </code>
                  );
                }
                return (
                  <code
                    className="block bg-gray-50 text-gray-900 p-4 rounded-md overflow-x-auto text-sm font-mono my-4 leading-6 border border-gray-300"
                    {...props}
                  >
                    {children}
                  </code>
                );
              },
              ul: ({ node, children, ...props }) => (
                <ul
                  className="space-y-2 my-4 ml-6 list-disc marker:text-gray-400"
                  {...props}
                >
                  {children}
                </ul>
              ),
              ol: ({ node, children, ...props }) => (
                <ol
                  className="space-y-2 my-4 ml-6 list-decimal marker:text-gray-500 marker:font-medium"
                  {...props}
                >
                  {children}
                </ol>
              ),
              li: ({ node, children, ...props }) => (
                <li
                  className="text-base leading-6 text-gray-700 pl-2"
                  {...props}
                >
                  {children}
                </li>
              ),
              blockquote: ({ node, children, ...props }) => (
                <blockquote
                  className="border-l-4 border-gray-300 bg-gray-50 pl-4 pr-4 py-2 my-4 text-base text-gray-700"
                  {...props}
                >
                  {children}
                </blockquote>
              ),
              table: ({ node, children, ...props }) => (
                <div className="overflow-x-auto my-6">
                  <table
                    className="min-w-full border-collapse border border-gray-300"
                    {...props}
                  >
                    {children}
                  </table>
                </div>
              ),
              thead: ({ node, children, ...props }) => (
                <thead
                  className="bg-gray-100"
                  {...props}
                >
                  {children}
                </thead>
              ),
              th: ({ node, children, ...props }) => (
                <th
                  className="px-4 py-2 text-left text-sm font-semibold text-gray-900 border border-gray-300"
                  {...props}
                >
                  {children}
                </th>
              ),
              tbody: ({ node, children, ...props }) => (
                <tbody
                  className="bg-white"
                  {...props}
                >
                  {children}
                </tbody>
              ),
              tr: ({ node, children, ...props }) => (
                <tr
                  className="hover:bg-gray-50 transition-colors"
                  {...props}
                >
                  {children}
                </tr>
              ),
              td: ({ node, children, ...props }) => (
                <td
                  className="px-4 py-2 text-sm text-gray-700 border border-gray-300"
                  {...props}
                >
                  {children}
                </td>
              ),
              hr: ({ node, ...props }) => (
                <hr
                  className="my-8 border-t border-gray-200"
                  {...props}
                />
              ),
              a: ({ node, children, ...props }) => (
                <a
                  className="text-blue-600 hover:text-blue-700 underline decoration-blue-300 hover:decoration-blue-500 transition-colors"
                  {...props}
                >
                  {children}
                </a>
              ),
            }}
          >
            {pageContent}
          </ReactMarkdown>
        </div>
```

---

## Style 3 - Warm/Friendly (Colorful, Inviting)

**Characteristics:**
- Medium text: 18px (text-lg) for body
- Warm orange/amber accents
- Rounded corners everywhere
- Friendly and inviting
- Best for: Casual learning, friendly tone

**To apply:** Replace lines 153-357 with:

```tsx
        {/* STYLE 3: Warm/Friendly - Colorful, rounded, inviting */}
        <div className="max-w-[850px] mx-auto px-18 py-14">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              h2: ({ node, children, ...props }) => (
                <h2
                  className="text-4xl font-bold text-gray-900 mt-14 mb-5 first:mt-0"
                  {...props}
                >
                  {children}
                </h2>
              ),
              h3: ({ node, children, ...props }) => (
                <h3
                  className="text-3xl font-semibold text-gray-800 mt-10 mb-4"
                  {...props}
                >
                  {children}
                </h3>
              ),
              h4: ({ node, children, ...props }) => (
                <h4
                  className="text-2xl font-semibold text-gray-800 mt-7 mb-3"
                  {...props}
                >
                  {children}
                </h4>
              ),
              h5: ({ node, children, ...props }) => (
                <h5
                  className="text-xl font-semibold text-gray-800 mt-5 mb-2"
                  {...props}
                >
                  {children}
                </h5>
              ),
              h6: ({ node, children, ...props }) => (
                <h6
                  className="text-lg font-semibold text-gray-700 mt-4 mb-2"
                  {...props}
                >
                  {children}
                </h6>
              ),
              p: ({ node, children, ...props }) => (
                <p
                  className="text-lg leading-7 text-gray-700 mb-5"
                  {...props}
                >
                  {children}
                </p>
              ),
              strong: ({ node, children, ...props }) => (
                <strong
                  className="font-bold text-gray-900"
                  {...props}
                >
                  {children}
                </strong>
              ),
              em: ({ node, children, ...props }) => (
                <em
                  className="italic text-gray-700"
                  {...props}
                >
                  {children}
                </em>
              ),
              code: ({ node, inline, className, children, ...props }) => {
                if (inline) {
                  return (
                    <code
                      className="px-2 py-0.5 bg-orange-50 text-orange-700 rounded-md font-mono text-sm"
                      {...props}
                    >
                      {children}
                    </code>
                  );
                }
                return (
                  <code
                    className="block bg-gray-800 text-gray-100 p-5 rounded-xl overflow-x-auto text-sm font-mono my-6 leading-6"
                    {...props}
                  >
                    {children}
                  </code>
                );
              },
              ul: ({ node, children, ...props }) => (
                <ul
                  className="space-y-2 my-5 ml-7 list-disc marker:text-orange-500"
                  {...props}
                >
                  {children}
                </ul>
              ),
              ol: ({ node, children, ...props }) => (
                <ol
                  className="space-y-2 my-5 ml-7 list-decimal marker:text-orange-600 marker:font-medium"
                  {...props}
                >
                  {children}
                </ol>
              ),
              li: ({ node, children, ...props }) => (
                <li
                  className="text-lg leading-7 text-gray-700 pl-2"
                  {...props}
                >
                  {children}
                </li>
              ),
              blockquote: ({ node, children, ...props }) => (
                <blockquote
                  className="border-l-4 border-orange-400 bg-orange-50 pl-5 pr-4 py-3 my-6 text-base text-gray-700 rounded-r-lg"
                  {...props}
                >
                  {children}
                </blockquote>
              ),
              table: ({ node, children, ...props }) => (
                <div className="overflow-x-auto my-7 rounded-xl border border-orange-200">
                  <table
                    className="min-w-full divide-y divide-orange-200"
                    {...props}
                  >
                    {children}
                  </table>
                </div>
              ),
              thead: ({ node, children, ...props }) => (
                <thead
                  className="bg-orange-50"
                  {...props}
                >
                  {children}
                </thead>
              ),
              th: ({ node, children, ...props }) => (
                <th
                  className="px-5 py-3 text-left text-base font-semibold text-gray-900"
                  {...props}
                >
                  {children}
                </th>
              ),
              tbody: ({ node, children, ...props }) => (
                <tbody
                  className="bg-white divide-y divide-orange-100"
                  {...props}
                >
                  {children}
                </tbody>
              ),
              tr: ({ node, children, ...props }) => (
                <tr
                  className="hover:bg-orange-50 transition-colors"
                  {...props}
                >
                  {children}
                </tr>
              ),
              td: ({ node, children, ...props }) => (
                <td
                  className="px-5 py-3 text-base text-gray-700"
                  {...props}
                >
                  {children}
                </td>
              ),
              hr: ({ node, ...props }) => (
                <hr
                  className="my-10 border-t-2 border-orange-200"
                  {...props}
                />
              ),
              a: ({ node, children, ...props }) => (
                <a
                  className="text-orange-600 hover:text-orange-700 underline decoration-orange-300 hover:decoration-orange-500 transition-colors font-medium"
                  {...props}
                >
                  {children}
                </a>
              ),
            }}
          >
            {pageContent}
          </ReactMarkdown>
        </div>
```

---

## How to Switch Styles

1. Open `/Users/yuzhe/Desktop/university-study-agent/frontend/components/study/GeneratedContentViewer.tsx`
2. Find line 153 (starts with `{/* STYLE`)
3. Select from line 153 to line 357 (the entire style block)
4. Delete and paste one of the style blocks above
5. Save - the dev server will auto-reload

---

## Quick Comparison

| Feature | Style 1 (Current) | Style 2 | Style 3 |
|---------|-------------------|---------|---------|
| Body text size | 20px (xl) | 16px (base) | 18px (lg) |
| Feel | Elegant, spacious | Compact, technical | Warm, friendly |
| Code blocks | Dark (gray-900) | Light (gray-50) | Dark (gray-800) |
| Accents | Gray | Gray | Orange |
| Best for | Long reading | Dense content | Casual learning |
| Spacing | Very spacious | Compact | Medium |

---

## Currently Applied

✅ **Style 1: Medium/Reading** - Larger text (20px), elegant, spacious
