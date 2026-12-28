import { Card } from '../../core/api/api';

export interface Message {
  readonly from: 'assistant' | 'customer';
  readonly text: string;
  readonly cards?: readonly Card[];
}
