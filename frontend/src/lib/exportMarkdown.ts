import type { Question } from '@/types/question';
import { QUESTION_STATUS_LABELS, QUESTION_TYPE_LABELS } from './format';

export interface ExportOptions {
  title: string;
  /** true: kunci jawaban & penjelasan di bawah tiap soal. false: lembar soal, kunci di lampiran akhir. */
  includeAnswers: boolean;
}

function questionBlock(q: Question, index: number, includeAnswers: boolean) {
  const meta = [
    `**Tipe:** ${QUESTION_TYPE_LABELS[q.question_type] ?? q.question_type}`,
    `**Level:** ${q.bloom_level}`,
    includeAnswers ? `**Status:** ${QUESTION_STATUS_LABELS[q.status] ?? q.status}` : null,
  ]
    .filter(Boolean)
    .join(' · ');

  const lines = [`## Soal ${index}`, '', meta, '', q.question_text.trim(), ''];

  if (includeAnswers) {
    lines.push(`**Kunci jawaban:** ${q.answer_key.trim()}`, '');
    if (q.explanation) lines.push(`**Penjelasan:** ${q.explanation.trim()}`, '');
    if (q.source_reference) lines.push(`**Referensi materi:** ${q.source_reference.trim()}`, '');
  }
  return lines.join('\n');
}

/** Susun daftar soal menjadi dokumen Markdown siap cetak/bagikan. */
export function questionsToMarkdown(questions: Question[], { title, includeAnswers }: ExportOptions) {
  const date = new Intl.DateTimeFormat('id-ID', { dateStyle: 'long' }).format(new Date());
  const parts = [`# ${title}`, '', `_Diekspor ${date} · ${questions.length} soal_`, ''];

  questions.forEach((q, i) => parts.push(questionBlock(q, i + 1, includeAnswers), '---', ''));

  if (!includeAnswers && questions.length) {
    parts.push('## Kunci Jawaban', '');
    questions.forEach((q, i) => parts.push(`${i + 1}. ${q.answer_key.trim()}`));
    parts.push('');
  }
  return parts.join('\n');
}

function csvCell(value: string | number | null | undefined) {
  const s = String(value ?? '');
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

/** Daftar soal sebagai CSV (BOM UTF-8 agar Excel membaca karakter dengan benar). */
export function questionsToCsv(questions: Question[], includeAnswers: boolean) {
  const header = ['No', 'Tipe', 'Level Bloom', 'Soal'];
  if (includeAnswers) header.push('Kunci Jawaban', 'Penjelasan', 'Referensi Materi', 'Status');
  const rows = questions.map((q, i) => {
    const row: (string | number | null | undefined)[] = [
      i + 1,
      QUESTION_TYPE_LABELS[q.question_type] ?? q.question_type,
      q.bloom_level,
      q.question_text.trim(),
    ];
    if (includeAnswers) {
      row.push(
        q.answer_key.trim(),
        q.explanation?.trim(),
        q.source_reference?.trim(),
        QUESTION_STATUS_LABELS[q.status] ?? q.status,
      );
    }
    return row.map(csvCell).join(',');
  });
  return '﻿' + [header.map(csvCell).join(','), ...rows].join('\r\n');
}

function escapeHtml(s: string) {
  return s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!);
}

/** Dokumen HTML siap cetak. includeAnswers=false: soal saja, tanpa kunci. */
export function questionsToPrintHtml(questions: Question[], { title, includeAnswers }: ExportOptions) {
  const date = new Intl.DateTimeFormat('id-ID', { dateStyle: 'long' }).format(new Date());
  const field = (label: string, value?: string | null) =>
    value?.trim() ? `<p class="field"><b>${label}:</b> ${escapeHtml(value.trim())}</p>` : '';
  const items = questions
    .map((q, i) => {
      const meta = [
        QUESTION_TYPE_LABELS[q.question_type] ?? q.question_type,
        q.bloom_level,
        includeAnswers ? (QUESTION_STATUS_LABELS[q.status] ?? q.status) : null,
      ]
        .filter(Boolean)
        .map((m) => escapeHtml(String(m)))
        .join(' · ');
      const answers = includeAnswers
        ? field('Kunci jawaban', q.answer_key) +
          field('Penjelasan', q.explanation) +
          field('Referensi materi', q.source_reference)
        : '';
      return `<section><h2>Soal ${i + 1}</h2><p class="meta">${meta}</p><p class="text">${escapeHtml(q.question_text.trim())}</p>${answers}</section>`;
    })
    .join('');
  return `<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><title>${escapeHtml(title)}</title><style>
body{font-family:system-ui,sans-serif;font-size:11pt;line-height:1.5;color:#000;margin:0}
h1{font-size:16pt;margin:0 0 4px}.sub{color:#555;margin:0 0 16px}
section{break-inside:avoid;border-top:1px solid #ccc;padding:8px 0}
h2{font-size:12pt;margin:0}.meta{color:#555;font-size:9pt;margin:2px 0 6px}
.text,.field{white-space:pre-wrap;margin:4px 0}
@page{margin:18mm}
</style></head><body><h1>${escapeHtml(title)}</h1><p class="sub">Diekspor ${date} · ${questions.length} soal</p>${items}</body></html>`;
}

/** Buka dialog cetak browser (pilih "Simpan sebagai PDF") lewat iframe tersembunyi, tanpa pop-up. */
export function printHtml(html: string) {
  const iframe = document.createElement('iframe');
  iframe.style.cssText = 'position:fixed;width:0;height:0;border:0;';
  iframe.srcdoc = html;
  iframe.onload = () => {
    const win = iframe.contentWindow!;
    win.addEventListener('afterprint', () => iframe.remove());
    win.focus();
    win.print();
  };
  document.body.appendChild(iframe);
}

/** Picu unduhan file teks di browser. */
export function downloadTextFile(filename: string, content: string, mime = 'text/markdown;charset=utf-8') {
  const url = URL.createObjectURL(new Blob([content], { type: mime }));
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Nama file aman: "Bank Soal" → "bank-soal-2026-10-15.md". */
export function exportFilename(base: string, ext = 'md') {
  const slug = base
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[^\w\s-]/g, '')
    .trim()
    .replace(/[\s_]+/g, '-')
    .slice(0, 60);
  return `${slug || 'soal'}-${new Date().toISOString().slice(0, 10)}.${ext}`;
}
