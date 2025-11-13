
import { Injectable } from '@nestjs/common';
import { Pool } from 'pg';
@Injectable()
export class ReportsService {
  pool: Pool;
  constructor(){
    const conn = process.env.DATABASE_URL || 'postgresql://user:pass@localhost:5432/salesdb';
    this.pool = new Pool({ connectionString: conn });
  }
  async getDailyAggregates(date: string){
    const res = await this.pool.query('SELECT date, channel, total_sales, total_revenue FROM daily_aggregates WHERE date = $1 ORDER BY channel', [date]);
    return res.rows;
  }
  async getTopProducts(date: string, limit: number){
    const res = await this.pool.query('SELECT product_id, total_quantity, total_revenue FROM top_products WHERE date = $1 ORDER BY total_quantity DESC, total_revenue DESC LIMIT $2', [date, limit]);
    return res.rows;
  }
}
