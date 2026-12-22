export function FilmRibbon() {
  return (
    <svg className="intro-film" viewBox="0 0 1056 174" fill="#fd6231">
      <defs>
        <linearGradient id="emulsion" x1="0" y1="0" x2="0.12" y2="1">
          <stop stopColor="#ff9964" />
          <stop offset=".14" stopColor="#fd6231" />
          <stop offset=".52" stopColor="#e14b18" />
          <stop offset=".88" stopColor="#fd6231" />
          <stop offset="1" stopColor="#ff8451" />
        </linearGradient>
        <linearGradient id="underside" gradientTransform="rotate(38 .5 .5)">
          <stop stopColor="#98280a" />
          <stop offset=".48" stopColor="#d54611" />
          <stop offset="1" stopColor="#bb380e" />
        </linearGradient>
        <linearGradient id="glint">
          <stop stopColor="#fff4cb" stopOpacity="0" />
          <stop offset=".52" stopColor="#fff4cb" stopOpacity=".55" />
          <stop offset="1" stopColor="#fff4cb" stopOpacity="0" />
        </linearGradient>
        <path id="film" />
        <path id="fold" />
        <clipPath id="film-edge">
          <use href="#film" />
        </clipPath>
        <clipPath id="front-face">
          <path d="M157 75H227L293 10Q301 2 311 2A27 27 0 0 1 338 29L285 91L237 137Q228 144 219 136Z" />
        </clipPath>
        <clipPath id="downstroke">
          <path d="M285 90L338 28V173H285Z" />
        </clipPath>
        <clipPath id="emulsion-light">
          <use href="#film" />
          <use href="#fold" />
        </clipPath>
      </defs>
      <use href="#fold" fill="url(#underside)" />
      <use
        href="#film"
        fill="url(#emulsion)"
        stroke="#ff9e6c"
        strokeWidth="1"
      />
      <g stroke="#fff9ef" fill="none" clipPath="url(#film-edge)">
        <path id="holes" strokeWidth="13" strokeDasharray="10 10.5" />
        <path id="reverse" strokeWidth="7" strokeDasharray="9 11.5" />
      </g>
      <g clipPath="url(#front-face)">
        <path id="rise" fill="url(#emulsion)" />
      </g>
      <g clipPath="url(#downstroke)">
        <rect id="leg" x="285" width="53" />
      </g>
      <g clipPath="url(#emulsion-light)">
        <rect
          id="sheen"
          y="-500"
          width="130"
          height="1000"
          fill="url(#glint)"
          transform="skewX(-18)"
        />
      </g>
    </svg>
  )
}
