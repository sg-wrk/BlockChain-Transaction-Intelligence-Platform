import { Box, Typography } from "@mui/material";

/**
 * Lightweight, dependency-free Markdown renderer tuned for AI narratives.
 * Supports: #/##/### headings, **bold**, *italic* / _italic_, `inline code`,
 * unordered (-, *) and ordered (1.) lists, and blank-line separated paragraphs.
 * Everything renders through MUI Typography so it inherits the app theme.
 */

// Parse inline formatting (**bold**, *italic*, _italic_, `code`) into React nodes.
function renderInline(text, keyPrefix) {
  const tokens = [];
  const regex = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*\n]+\*|_[^_\n]+_)/g;
  let lastIndex = 0;
  let match;
  let i = 0;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      tokens.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    const key = `${keyPrefix}-i${i++}`;
    if (token.startsWith("**")) {
      tokens.push(
        <Box component="strong" key={key} sx={{ fontWeight: 700, color: "text.primary" }}>
          {token.slice(2, -2)}
        </Box>
      );
    } else if (token.startsWith("`")) {
      tokens.push(
        <Box
          component="code"
          key={key}
          sx={{
            fontFamily: "monospace",
            fontSize: "0.85em",
            px: 0.5,
            py: 0.1,
            borderRadius: 1,
            bgcolor: "rgba(255,255,255,0.06)",
          }}
        >
          {token.slice(1, -1)}
        </Box>
      );
    } else {
      // *italic* or _italic_
      tokens.push(
        <Box component="em" key={key} sx={{ fontStyle: "italic" }}>
          {token.slice(1, -1)}
        </Box>
      );
    }
    lastIndex = match.index + token.length;
  }
  if (lastIndex < text.length) {
    tokens.push(text.slice(lastIndex));
  }
  return tokens;
}

export default function MarkdownText({ text, dense = false, color = "text.secondary" }) {
  if (!text) return null;

  const lines = String(text).replace(/\r\n/g, "\n").split("\n");
  const blocks = [];
  let listBuffer = [];
  let listOrdered = false;

  const flushList = () => {
    if (!listBuffer.length) return;
    const items = listBuffer;
    const ordered = listOrdered;
    blocks.push(
      <Box
        key={`list-${blocks.length}`}
        component={ordered ? "ol" : "ul"}
        sx={{ my: 0.5, pl: 2.5, "& li": { mb: 0.3 } }}
      >
        {items.map((item, idx) => (
          <Typography key={idx} component="li" variant="body2" color={color} sx={{ lineHeight: 1.55 }}>
            {renderInline(item, `li-${blocks.length}-${idx}`)}
          </Typography>
        ))}
      </Box>
    );
    listBuffer = [];
    listOrdered = false;
  };

  lines.forEach((rawLine, index) => {
    const line = rawLine.trim();

    if (!line) {
      flushList();
      return;
    }

    // Horizontal rule (---, ***, ___) — drop the separator entirely.
    if (/^([-*_])\1{2,}$/.test(line)) {
      flushList();
      return;
    }

    // Headings
    const headingMatch = /^(#{1,6})\s+(.*)$/.exec(line);
    if (headingMatch) {
      flushList();
      const level = headingMatch[1].length;
      const content = headingMatch[2];
      const variant = level <= 1 ? "subtitle1" : level === 2 ? "subtitle2" : "body2";
      blocks.push(
        <Typography
          key={`h-${index}`}
          variant={variant}
          sx={{ fontWeight: 700, color: "text.primary", mt: blocks.length ? 1 : 0, mb: 0.3 }}
        >
          {renderInline(content, `h-${index}`)}
        </Typography>
      );
      return;
    }

    // Unordered list item
    const ulMatch = /^[-*+]\s+(.*)$/.exec(line);
    if (ulMatch) {
      if (listBuffer.length && listOrdered) flushList();
      listOrdered = false;
      listBuffer.push(ulMatch[1]);
      return;
    }

    // Ordered list item
    const olMatch = /^\d+[.)]\s+(.*)$/.exec(line);
    if (olMatch) {
      if (listBuffer.length && !listOrdered) flushList();
      listOrdered = true;
      listBuffer.push(olMatch[1]);
      return;
    }

    // Paragraph
    flushList();
    blocks.push(
      <Typography
        key={`p-${index}`}
        variant="body2"
        color={color}
        sx={{ lineHeight: 1.6, mb: dense ? 0.3 : 0.6 }}
      >
        {renderInline(line, `p-${index}`)}
      </Typography>
    );
  });

  flushList();

  return <Box sx={{ "& > *:first-of-type": { mt: 0 } }}>{blocks}</Box>;
}
