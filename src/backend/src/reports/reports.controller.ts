
import { Controller, Get, Query } from '@nestjs/common';
import { ReportsService } from './reports.service';
@Controller('reports')
export class ReportsController {
  constructor(private readonly reportsService: ReportsService) {}
  @Get('daily')
  async getDaily(@Query('date') date: string){
    return this.reportsService.getDailyAggregates(date);
  }
  @Get('top-products')
  async getTop(@Query('date') date: string, @Query('limit') limit='5'){
    return this.reportsService.getTopProducts(date, parseInt(limit,10));
  }
}
