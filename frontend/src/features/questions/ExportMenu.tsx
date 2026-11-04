'use client';

import { ActionIcon, Button, Menu, Tooltip } from '@mantine/core';
import { useClipboard } from '@mantine/hooks';
import { notifications } from '@mantine/notifications';
import { IconClipboardCopy, IconDownload, IconFileSpreadsheet, IconPrinter } from '@tabler/icons-react';
import {
  downloadTextFile,
  exportFilename,
  printHtml,
  questionsToCsv,
  questionsToMarkdown,
  questionsToPrintHtml,
} from '@/lib/exportMarkdown';
import type { Question } from '@/types/question';

/** Menu ekspor soal: PDF (via dialog cetak) atau CSV, dengan/tanpa jawaban, atau salin Markdown. */
export function ExportMenu({
  questions,
  title,
  compact,
  label = 'Ekspor',
}: {
  questions: Question[];
  title: string;
  compact?: boolean;
  label?: string;
}) {
  const clipboard = useClipboard();
  const disabled = questions.length === 0;

  const pdf = (includeAnswers: boolean) => printHtml(questionsToPrintHtml(questions, { title, includeAnswers }));
  const csv = (includeAnswers: boolean) =>
    downloadTextFile(
      exportFilename(includeAnswers ? title : `${title} soal saja`, 'csv'),
      questionsToCsv(questions, includeAnswers),
      'text/csv;charset=utf-8',
    );

  const copy = () => {
    clipboard.copy(questionsToMarkdown(questions, { title, includeAnswers: true }));
    notifications.show({
      color: 'green',
      message: `${questions.length} soal disalin sebagai Markdown.`,
    });
  };

  const target = compact ? (
    <Tooltip label="Ekspor soal">
      <ActionIcon disabled={disabled} aria-label="Ekspor soal">
        <IconDownload size={16} aria-hidden />
      </ActionIcon>
    </Tooltip>
  ) : (
    <Button variant="default" leftSection={<IconDownload size={16} aria-hidden />} disabled={disabled}>
      {label} ({questions.length})
    </Button>
  );

  const formatItems = (includeAnswers: boolean) => (
    <>
      <Menu.Item leftSection={<IconPrinter size={16} aria-hidden />} onClick={() => pdf(includeAnswers)}>
        Cetak / simpan PDF
      </Menu.Item>
      <Menu.Item leftSection={<IconFileSpreadsheet size={16} aria-hidden />} onClick={() => csv(includeAnswers)}>
        Unduh CSV
      </Menu.Item>
    </>
  );

  return (
    <Menu position="bottom-end" width={260}>
      <Menu.Target>{target}</Menu.Target>
      <Menu.Dropdown>
        <Menu.Label>Soal + jawaban · {questions.length} soal</Menu.Label>
        {formatItems(true)}
        <Menu.Divider />
        <Menu.Label>Soal saja (tanpa jawaban)</Menu.Label>
        {formatItems(false)}
        <Menu.Divider />
        <Menu.Item leftSection={<IconClipboardCopy size={16} aria-hidden />} onClick={copy}>
          Salin ke clipboard (Markdown)
        </Menu.Item>
      </Menu.Dropdown>
    </Menu>
  );
}
