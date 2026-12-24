import {
  Brain,
  Compass,
  Heart,
  HeartHandshake,
  History,
  Laugh,
  Leaf,
  Search,
  Sparkles,
  Sun,
  Telescope,
  Droplet,
  Zap,
} from 'lucide-react'

export const emotionDetails = {
  comforting: { label: 'Comforted', icon: HeartHandshake },
  funny: { label: 'Amused', icon: Laugh },
  emotional: { label: 'Moved', icon: Droplet },
  'feel-good': { label: 'Uplifted', icon: Sun },
  relaxing: { label: 'Relaxed', icon: Leaf },
  exciting: { label: 'Excited', icon: Zap },
  'mind-bending': { label: 'Challenged', icon: Brain },
  romantic: { label: 'In love', icon: Heart },
  adventurous: { label: 'Adventurous', icon: Compass },
  fantasy: { label: 'Enchanted', icon: Sparkles },
  nostalgic: { label: 'Nostalgic', icon: History },
  mystery: { label: 'Intrigued', icon: Search },
  discovery: { label: 'Inspired', icon: Telescope },
}

export const moodGoals: Record<string, (keyof typeof emotionDetails)[]> = {
  sad: ['comforting', 'funny', 'emotional', 'feel-good'],
  stressed: ['relaxing', 'comforting', 'funny'],
  bored: ['exciting', 'mind-bending', 'funny'],
  happy: ['feel-good', 'funny', 'exciting'],
  romantic: ['romantic', 'comforting', 'emotional'],
  adventurous: ['adventurous', 'exciting', 'fantasy'],
  nostalgic: ['comforting', 'nostalgic', 'feel-good'],
  curious: ['mind-bending', 'mystery', 'discovery'],
}
