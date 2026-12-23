export const moodGoals: Record<
  string,
  { label: string; emotions: string[] }[]
> = {
  sad: [
    { label: 'Comfort me', emotions: ['comforting'] },
    { label: 'Make me laugh', emotions: ['funny'] },
    { label: 'Let me cry', emotions: ['emotional'] },
    { label: 'Cheer me up', emotions: ['feel-good'] },
  ],
  stressed: [
    { label: 'Help me relax', emotions: ['relaxing'] },
    { label: 'Comfort me', emotions: ['comforting'] },
    { label: 'Make me laugh', emotions: ['funny'] },
  ],
  bored: [
    { label: 'Give me excitement', emotions: ['exciting'] },
    { label: 'Challenge my mind', emotions: ['mind-bending'] },
    { label: 'Make me laugh', emotions: ['funny'] },
  ],
  happy: [
    { label: 'Keep it uplifting', emotions: ['feel-good'] },
    { label: 'Make me laugh', emotions: ['funny'] },
    { label: 'Give me excitement', emotions: ['exciting'] },
  ],
  romantic: [
    { label: 'A love story', emotions: ['romantic'] },
    { label: 'Something comforting', emotions: ['comforting'] },
    { label: 'Something emotional', emotions: ['emotional'] },
  ],
  adventurous: [
    { label: 'Explore somewhere new', emotions: ['adventurous'] },
    { label: 'Give me excitement', emotions: ['exciting'] },
    { label: 'A fantasy escape', emotions: ['fantasy'] },
  ],
  nostalgic: [
    { label: 'Comfort me', emotions: ['comforting'] },
    { label: 'Remember the past', emotions: ['nostalgic'] },
    { label: 'Cheer me up', emotions: ['feel-good'] },
  ],
  curious: [
    { label: 'Challenge my mind', emotions: ['mind-bending'] },
    { label: 'Solve a mystery', emotions: ['mystery'] },
    { label: 'Discover something', emotions: ['discovery'] },
  ],
}

export const refinementGoals = [
  { label: 'Something lighter', emotions: ['feel-good'] },
  { label: 'Make me laugh', emotions: ['funny'] },
  { label: 'More suspense', emotions: ['suspenseful'] },
  { label: 'Help me unwind', emotions: ['relaxing'] },
]
