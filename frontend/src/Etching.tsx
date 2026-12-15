// Neutral, locally drawn journal ornament. It has no map coordinates.
import { memo } from 'react'
export function Compass({ size = 42 }: { size?: number }) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      stroke="currentColor"
    >
      <circle cx="32" cy="32" r="22" />
      <circle cx="32" cy="32" r="25" strokeWidth=".65" strokeDasharray="1 3" />
      {Array.from({ length: 8 }, (_, i) => (
        <g key={i} transform={'rotate(' + i * 45 + ' 32 32)'}>
          <path
            d={i % 2 ? 'M32 12L36 32H28Z' : 'M32 1L37 32H27Z'}
            fill="#1d201e"
          />
          <path
            d={i % 2 ? 'M32 12L32 32H28Z' : 'M32 1L32 32H27Z'}
            fill="currentColor"
          />
        </g>
      ))}
      <circle cx="32" cy="32" r="6" fill="#1d201e" />
      <circle cx="32" cy="32" r="2" fill="currentColor" />
    </svg>
  )
}
export const Etching = memo(function Etching() {
  let seed = 47
  const rnd = () => {
    seed = (seed * 16807) % 2147483647
    return seed / 2147483647
  }
  const ridge = (
    base: number,
    amp: number,
    phase: number,
    fill: string,
    forest: number,
  ) => {
    const points = Array.from({ length: 251 }, (_, i) => {
      let x = i * 4
      return [
        x,
        base +
          amp *
            (Math.sin(i / 19 + phase) * 0.66 +
              Math.sin(i / 9 + phase) * 0.25 +
              Math.cos(i / 4.2) * 0.11 +
              Math.sin(i / 2) * 0.07 +
              (rnd() - 0.5) * 0.12),
      ]
    })
    return (
      <g>
        <path
          d={'M' + points.map((p) => p.join(' ')).join('L') + 'V280H0Z'}
          fill={fill}
          stroke={fill}
        />
        {forest === 0 ? (
          <path
            stroke="#f3cb86"
            strokeWidth=".8"
            opacity=".18"
            d={points
              .filter((p, i) => i > 0 && p[1] > points[i - 1][1])
              .map(
                ([x, y]) =>
                  'M' +
                  x +
                  ' ' +
                  (y + 2) +
                  'l' +
                  -rnd() * 19 +
                  ' ' +
                  rnd() * 32,
              )
              .join('')}
          />
        ) : (
          points.map(([x, y], i) => (
            <use
              href="#fir"
              key={i}
              fill={fill}
              transform={
                'translate(' +
                x +
                ' ' +
                (y + 4) +
                ') scale(' +
                (0.12 + rnd()) * forest +
                ')'
              }
            />
          ))
        )}
      </g>
    )
  }
  return (
    <svg
      viewBox="0 0 1000 260"
      preserveAspectRatio="xMaxYMid slice"
      className="etch"
      aria-hidden="true"
    >
      <defs>
        <radialGradient id="sky" cx="70%" cy="53%" r="52%">
          <stop stopColor="#cbaa70" />
          <stop offset=".48" stopColor="#887653" />
          <stop offset="1" stopColor="#40443c" />
        </radialGradient>
        <linearGradient id="mist" x1="0" y1="0" x2="0" y2="1">
          <stop stopColor="#cfad73" stopOpacity="0" />
          <stop offset="1" stopColor="#c49c67" stopOpacity=".55" />
        </linearGradient>
        <filter id="grain">
          <feTurbulence
            baseFrequency=".55"
            numOctaves="3"
            stitchTiles="stitch"
          />
        </filter>
        <path
          id="fir"
          d="M0 -69L-3 -53L-1 -54L-6 -45L-2 -46L-8 -36L-3 -37L-10 -26L-4 -27L-12 -16L-5 -18L-14 -7L-1 -8L-1 1H1V-8L12 -6L5 -16L10 -14L4 -25L10 -23L4 -36L8 -34L3 -47L6 -43L2 -55L3 -54Z"
        />
        <g id="tower">
          <path d="M-5 0L-4 -29L-6 -31L-4 -33L0 -44L4 -33L6 -31L4 -29L5 0Z" />
          <path d="M0 -43V-49" stroke="currentColor" strokeWidth=".7" />
        </g>
      </defs>
      <rect width="1000" height="260" fill="url(#sky)" />
      <g stroke="#ecd195" fill="none" opacity=".53">
        <circle cx="722" cy="99" r="73" strokeWidth=".55" />
        <circle
          cx="722"
          cy="99"
          r="78"
          strokeWidth=".6"
          strokeDasharray="1 4"
        />
        {Array.from({ length: 32 }, (_, i) => (
          <path
            key={i}
            transform={'rotate(' + i * 11.25 + ' 722 99)'}
            d={i % 4 ? 'M722 19V25' : 'M722 5V35'}
            strokeWidth=".6"
          />
        ))}
      </g>
      <circle cx="722" cy="99" r="47" fill="#efd198" opacity=".88" />
      {Array.from({ length: 80 }, (_, i) => (
        <path
          key={i}
          d={'M' + rnd() * 1000 + ' ' + rnd() * 140 + 'h' + (15 + rnd() * 180)}
          stroke="#fcdb9c"
          strokeWidth={0.5 + rnd()}
          opacity={rnd() * 0.21}
        />
      ))}
      {ridge(126, 49, 2.3, '#87795d', 0)}
      {ridge(152, 46, 4.9, '#625f4c', 0)}
      <rect width="1000" y="90" height="108" fill="url(#mist)" />
      <g fill="#47483c" color="#47483c" transform="translate(705 178)">
        <path d="M-107 10L-68 -12L-27 -28L31 -24L94 7ZM-7 -23L-6 -75L-9 -78L-6 -79L-6 -91L-8 -92L-5 -94L0 -126L5 -94L8 -92L6 -91L6 -79L9 -78L6 -75L8 -22Z" />
        <path
          d="M-4 -89v10m4 -11v10m4 -9v10M-4 -75v39m4 -39v39m4 -39v39"
          stroke="#b19b70"
          strokeWidth="1"
        />
        {Array.from({ length: 23 }, (_, i) => (
          <use
            key={i}
            href="#tower"
            transform={
              'translate(' +
              (i - 11) * 7 +
              ' ' +
              (-24 + Math.abs(i - 11) * 2.7) +
              ') scale(' +
              (rnd() * 0.63 + 0.23) +
              ')'
            }
          />
        ))}
        <path d="M-76 6V-11L-26 -28H26L75 -10V8Z" fill="#3d4036" />
        {[-64, -39, -15, 16, 42, 66].map((x, i) => (
          <use
            key={i}
            href="#tower"
            transform={'translate(' + x + ' 2) scale(.95)'}
            fill="#353b32"
          />
        ))}
      </g>
      {ridge(193, 16, 3.5, '#46483a', 0.16)}
      {ridge(218, 36, 1.1, '#303731', 0.45)}
      {ridge(249, 34, 2, '#202822', 0.65)}
      {[420, 483, 490, 876, 902, 928, 950, 970, 992].map((x, i) => (
        <use
          key={i}
          href="#fir"
          fill="#1b241f"
          transform={
            'translate(' + x + ' 279) scale(' + (rnd() * 1.55 + 1.2) + ')'
          }
        />
      ))}
      {[
        [807, 58],
        [821, 46],
        [838, 53],
        [610, 90],
        [596, 84],
      ].map(([x, y], i) => (
        <path
          d={'M' + x + ' ' + y + 'q4 -1 6 3q2 -4 7 -5'}
          key={i}
          fill="none"
          stroke="#363a31"
          strokeWidth="1.5"
        />
      ))}
      <rect
        width="1000"
        height="260"
        filter="url(#grain)"
        opacity=".12"
        style={{ mixBlendMode: 'overlay' }}
      />
    </svg>
  )
})
