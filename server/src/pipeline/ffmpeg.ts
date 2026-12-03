import { execFile } from 'node:child_process';

/** Lance FFmpeg sans passer par un shell (aucune injection possible via les arguments). */
export function ffmpeg(args: string[]): Promise<void> {
  return new Promise((resolve, reject) => {
    // Les serveurs ont souvent des dizaines de cœurs : sans limite, FFmpeg lance autant
    // de tâches parallèles et sa mémoire explose. On le cantonne à 2.
    const output = args.at(-1) as string;
    const full = [
      '-hide_banner', '-loglevel', 'error', '-y',
      '-filter_threads', '1', '-filter_complex_threads', '1',
      ...args.slice(0, -1),
      '-threads', '2',
      output,
    ];
    execFile('ffmpeg', full, { maxBuffer: 16 * 1024 * 1024 }, (error, _stdout, stderr) => {
      if (!error) return resolve();
      const killed = error.signal ? ` (arrêté par le système : ${error.signal}, sans doute faute de mémoire)` : '';
      reject(new Error(`FFmpeg a échoué${killed} : ${stderr.trim().slice(-800) || error.message}`));
    });
  });
}

export const WIDTH = 1080;
export const HEIGHT = 1920;
export const FPS = 30;
