export interface Message {
  readonly from: 'assistant' | 'customer';
  readonly text: string;
}
